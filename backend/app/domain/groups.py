"""Group orders: friends open a link and add their own dishes, and the host places one order.

Each dish is checked against the diet and allergies of the person who added it. Preview and placing are in
ordering.py, so a group order needs the same confirmation id as any other.
"""

import secrets
from datetime import timedelta

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session, joinedload, selectinload

from app.config import get_settings
from app.db.models import Cart, Dish, GroupItem, GroupOrder, Restaurant, User, utcnow
from app.domain import cart as carts
from app.domain import guardrails, offers
from app.domain.delivery import assert_deliverable
from app.domain.errors import DomainError
from app.domain.lifecycle import status_at
from app.domain.schemas import GroupLine, GroupOut, GroupPerson

OPEN_FOR = timedelta(days=1)
MAX_PEOPLE = 20
_WITH_EVERYTHING = (
    joinedload(GroupOrder.host),
    joinedload(GroupOrder.restaurant),
    joinedload(GroupOrder.order),
    selectinload(GroupOrder.items).options(joinedload(GroupItem.user), joinedload(GroupItem.dish)),
)


def _still_open():
    return (
        GroupOrder.order_id.is_(None),
        GroupOrder.closed_at.is_(None),
        GroupOrder.created_at > utcnow() - OPEN_FOR,
    )


def get(db: Session, group_id: str) -> GroupOrder:
    stmt = select(GroupOrder).where(GroupOrder.id == group_id).options(*_WITH_EVERYTHING)
    group = db.scalar(stmt.execution_options(populate_existing=True))
    if group is None:
        raise DomainError("GROUP_NOT_FOUND", "This group order does not exist. Check the link.")
    return group


def _load_open(db: Session, group_id: str) -> GroupOrder:
    """The group, locked until commit, so nobody can add a dish while the host is placing the order."""
    lock = update(GroupOrder).where(GroupOrder.id == group_id, *_still_open()).values(id=group_id)
    locked = db.execute(lock, execution_options={"synchronize_session": False}).rowcount
    group = get(db, group_id)
    if not locked:
        raise DomainError("GROUP_CLOSED", "This group order is closed, so it cannot change any more.")
    return group


def load_for_host(db: Session, user: User, group_id: str) -> GroupOrder:
    group = _load_open(db, group_id)
    if group.host_id != user.id:
        raise DomainError("NOT_THE_HOST", f"Only {group.host.name}, who started this order, can do that.")
    return group


def _hosted(user: User):
    return select(GroupOrder.id).where(GroupOrder.host_id == user.id, *_still_open())


def hosted_id(db: Session, user: User) -> str:
    """The host's open group. There is at most one."""
    group_id = db.scalar(_hosted(user))
    if group_id is None:
        raise DomainError("GROUP_NOT_FOUND", "You have no open group order. Start one first.")
    return group_id


def start(db: Session, user: User, restaurant_id: str | None = None) -> GroupOrder:
    """Open a group order, or return the one already open. A cart from the same restaurant moves into it."""
    cart = carts.load_cart(db, user)  # its lock also stops two requests from opening two groups
    wanted = restaurant_id.strip().upper() if restaurant_id else None
    if open_id := db.scalar(_hosted(user)):
        group = get(db, open_id)
        if wanted in (None, group.restaurant_id):
            return _move_cart(db, user, cart, group)
        raise DomainError(
            "GROUP_ALREADY_OPEN",
            f"A group order at {group.restaurant.name} is still open. Place it or close it first.",
        )
    restaurant = db.get(Restaurant, wanted or cart.restaurant_id or "")
    if restaurant is None:
        raise DomainError("GROUP_NEEDS_RESTAURANT", "Choose a restaurant for the group order first.")
    guardrails.assert_open(restaurant)
    assert_deliverable(user, restaurant)

    group = GroupOrder(id=secrets.token_urlsafe(12), host_id=user.id, restaurant_id=restaurant.id)
    group.offer_applied = cart.offer_applied and cart.restaurant_id == restaurant.id
    db.add(group)
    db.flush()
    return _move_cart(db, user, cart, get(db, group.id))


def _move_cart(db: Session, user: User, cart: Cart, group: GroupOrder) -> GroupOrder:
    if cart.restaurant_id != group.restaurant_id:
        return group
    chosen = {i.dish_id: i.quantity for i in group.items if i.user_id == user.id}
    for dish_id, quantity in [(i.dish_id, i.quantity) for i in cart.items]:
        group = set_quantity(db, user, group.id, dish_id, chosen.get(dish_id, 0) + quantity)
    carts.clear(cart)
    db.flush()
    return group


def set_quantity(db: Session, user: User, group_id: str, dish_id: str, quantity: int) -> GroupOrder:
    """How many of a dish this person wants. 0 removes it."""
    carts.check_quantity(quantity, 0)
    group = _load_open(db, group_id)
    dish_id = dish_id.strip().upper()
    mine = next((i for i in group.items if i.user_id == user.id and i.dish_id == dish_id), None)
    if quantity == 0:
        if mine:
            group.items.remove(mine)
    else:
        dish = db.get(Dish, dish_id)
        if dish is None or dish.restaurant_id != group.restaurant_id:
            raise DomainError("DISH_NOT_FOUND", f"{group.restaurant.name} has no dish with this id.")
        guardrails.assert_safe(user, dish)
        guardrails.assert_open(group.restaurant)
        people = {i.user_id for i in group.items} | {group.host_id}
        if user.id not in people and len(people) >= MAX_PEOPLE:
            raise DomainError("GROUP_FULL", f"A group order can have up to {MAX_PEOPLE} people.")
        if mine:
            mine.quantity = quantity
        else:
            group.items.append(GroupItem(user=user, dish=dish, quantity=quantity))
    db.flush()
    return group


def remove_line(db: Session, user: User, group_id: str, line_id: int) -> GroupOrder:
    """The host takes out anybody's dish, for example one that is holding up the order."""
    group = load_for_host(db, user, group_id)
    group.items = [i for i in group.items if i.id != line_id]
    db.flush()
    return group


def set_offer(db: Session, user: User, group_id: str, applied: bool) -> GroupOrder:
    group = load_for_host(db, user, group_id)
    offers.set_applied(group, carts.to_out(group).subtotal, applied)
    db.flush()
    return group


def close(db: Session, user: User, group_id: str) -> None:
    load_for_host(db, user, group_id).closed_at = utcnow()


def assert_all_safe(group: GroupOrder) -> None:
    """A friend's profile may have changed since. Say whose dish it is, but not their diet or allergy."""
    for item in group.items:
        if not guardrails.is_safe(item.user, item.dish):
            raise DomainError(
                "GROUP_DISH_UNSAFE",
                f"{item.dish.name} no longer suits {item.user.name}, who added it. Take it out to continue.",
            )


def list_open(db: Session, user: User) -> list[GroupOrder]:
    """Open groups this person hosts or has added a dish to, newest first."""
    joined = select(GroupItem.group_id).where(GroupItem.user_id == user.id)
    stmt = (
        select(GroupOrder)
        .where(or_(GroupOrder.host_id == user.id, GroupOrder.id.in_(joined)), *_still_open())
        .options(*_WITH_EVERYTHING)
        .order_by(GroupOrder.created_at.desc())
        .limit(10)
    )
    return list(db.scalars(stmt))


def _people(group: GroupOrder, viewer: User, discount: int) -> list[GroupPerson]:
    """The host first, then in the order they joined. Shares always add up to the exact total."""
    lines: dict[str, list[GroupItem]] = {group.host_id: []}
    names = {group.host_id: group.host.name}
    for item in group.items:
        lines.setdefault(item.user_id, []).append(item)
        names[item.user_id] = item.user.name
    whole = sum(i.dish.price * i.quantity for i in group.items)
    people, counted, taken_off = [], 0, 0
    for user_id, items in lines.items():
        subtotal = sum(i.dish.price * i.quantity for i in items)
        # Rounding the running total, not each share, leaves no rupee over.
        counted += subtotal
        off = discount * counted // whole if whole else 0
        people.append(
            GroupPerson(
                name=names[user_id],
                is_you=user_id == viewer.id,
                is_host=user_id == group.host_id,
                items=[
                    GroupLine(line_id=i.id, **carts.line_out(i.dish, i.quantity).model_dump()) for i in items
                ],
                subtotal=subtotal,
                share=subtotal - (off - taken_off),
            )
        )
        taken_off = off
    return people


def to_out(group: GroupOrder, viewer: User) -> GroupOut:
    now = utcnow()
    closes_at = group.created_at + OPEN_FOR
    is_open = group.closed_at is None and closes_at > now
    bill = carts.to_out(group)
    is_host = group.host_id == viewer.id
    return GroupOut(
        group_id=group.id,
        link=f"{get_settings().website}/group/{group.id}",
        state="ordered" if group.order else "open" if is_open else "closed",
        restaurant_id=group.restaurant_id,
        restaurant_name=group.restaurant.name,
        host_name=group.host.name,
        is_host=is_host,
        closes_at=closes_at,
        people=_people(group, viewer, bill.discount),
        subtotal=bill.subtotal,
        discount=bill.discount,
        total=bill.total,
        offer=offers.describe(group, bill.subtotal),
        order_id=group.order_id if is_host else None,
        order_status=status_at(group.order, now) if group.order else None,
        eta_minutes=group.order.eta_minutes if group.order else None,
    )

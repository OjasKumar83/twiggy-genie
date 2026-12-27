"""Preview, confirm, place, track and cancel.

The confirmation id lives here, in code, because a prompt can be talked out of a rule and a database
row cannot. An id authorises one exact cart, price and address, for one user, once, until it expires.
A group order goes through the same steps, so it gets the same protection.
"""

import hashlib
import json
import secrets
from datetime import datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.config import get_settings
from app.db.models import Basket, Confirmation, GroupOrder, Order, User, utcnow
from app.domain import cart as carts
from app.domain import groups, guardrails
from app.domain.delivery import assert_deliverable, travel_minutes
from app.domain.errors import DomainError
from app.domain.lifecycle import CANCEL_WINDOW, CANCELLABLE, status_at
from app.domain.schemas import CartOut, OrderOut, PlaceOrderResult, PreviewResult


def _load(db: Session, user: User, group_id: str | None) -> Basket:
    return groups.load_for_host(db, user, group_id) if group_id else carts.load_cart(db, user)


def _fingerprint(user: User, cart: Basket, out: CartOut) -> str:
    payload = [
        user.id,
        cart.restaurant_id,
        sorted((i.user_id, i.dish_id, i.quantity, i.dish.price) for i in cart.items),
        out.total,
        [user.address, user.lat, user.lng],
    ]
    return hashlib.sha256(json.dumps(payload).encode()).hexdigest()


def _validate(user: User, cart: Basket) -> None:
    """Re-check every rule: the profile, menu or opening status may have changed since the add."""
    if not cart.items or cart.restaurant is None:
        raise DomainError("CART_EMPTY", "The cart is empty. Add a dish first.")
    guardrails.assert_open(cart.restaurant)
    assert_deliverable(user, cart.restaurant)
    if isinstance(cart, GroupOrder):
        groups.assert_all_safe(cart)
        return
    for item in cart.items:
        guardrails.assert_safe(user, item.dish)


def _second_ask_reasons(cart: CartOut) -> list[str]:
    threshold = get_settings().high_value_threshold
    reasons = []
    if cart.subtotal > threshold:  # an offer must not hide a big order
        before = " before the offer" if cart.discount else ""
        reasons.append(f"The total of ₹{cart.subtotal}{before} is above ₹{threshold}.")
    return reasons


def _warnings(user: User, cart: CartOut) -> list[str]:
    """Shown on the bill. Going over the usual budget is worth saying, but does not need a second yes."""
    warnings = _second_ask_reasons(cart)
    if user.budget is not None and cart.total > user.budget:
        warnings.append(f"The total of ₹{cart.total} is above your usual budget of ₹{user.budget}.")
    if note := guardrails.label_note(user):
        warnings.append(note)
    return warnings


def _issue(db: Session, user: User, cart: Basket, out: CartOut, *, second: bool) -> Confirmation:
    confirmation = Confirmation(
        id=f"cnf_{secrets.token_urlsafe(24)}",
        user_id=user.id,
        group_id=cart.id if isinstance(cart, GroupOrder) else None,
        fingerprint=_fingerprint(user, cart, out),
        total=out.total,
        is_second_ask=second,
        expires_at=utcnow() + timedelta(seconds=get_settings().confirmation_ttl_seconds),
    )
    db.add(confirmation)
    db.flush()
    return confirmation


def _eta(user: User, cart: Basket) -> int:
    return max(i.dish.prep_minutes for i in cart.items) + travel_minutes(user, cart.restaurant)


def preview(
    db: Session, user: User, max_total: int | None = None, group_id: str | None = None
) -> PreviewResult:
    cart = _load(db, user, group_id)
    _validate(user, cart)
    out = carts.to_out(cart)
    if max_total is not None and out.total > max_total:
        raise DomainError(
            "OVER_REQUEST_LIMIT",
            f"The cart is ₹{out.total}, above the ₹{max_total} the user asked for. Change the cart or ask.",
        )
    confirmation = _issue(db, user, cart, out, second=False)
    return PreviewResult(
        confirmation_id=confirmation.id,
        expires_at=confirmation.expires_at,
        cart=out,
        delivery_address=user.address,
        eta_minutes=_eta(user, cart),
        warnings=_warnings(user, out),
        next_step="Show this preview to the user. Call place_order only after they explicitly say yes.",
    )


def _usable_confirmation(db: Session, user: User, confirmation_id: str, now: datetime) -> Confirmation:
    """The id must exist, belong to this user, be unused and still be in time."""
    confirmation = db.scalar(
        select(Confirmation).where(Confirmation.id == confirmation_id, Confirmation.user_id == user.id)
    )
    if confirmation is None:
        raise DomainError("CONFIRMATION_INVALID", "Unknown confirmation id. Call preview_order first.")
    if confirmation.used_at:
        raise DomainError("CONFIRMATION_USED", "This confirmation id was already used. Preview again.")
    if confirmation.expires_at <= now:
        raise DomainError("CONFIRMATION_EXPIRED", "This confirmation id has expired. Preview again.")
    return confirmation


def place(db: Session, user: User, confirmation_id: str) -> PlaceOrderResult:
    """The only way to an order. Everything is checked again here, whoever calls it."""
    now = utcnow()
    confirmation = _usable_confirmation(db, user, confirmation_id, now)
    cart = _load(db, user, confirmation.group_id)
    _validate(user, cart)
    out = carts.to_out(cart)
    if _fingerprint(user, cart, out) != confirmation.fingerprint:
        raise DomainError("CART_CHANGED", "The cart, price or address changed. Preview again.")

    # Atomic claim: if two requests race with the same id, exactly one updates the row.
    claimed = db.execute(
        update(Confirmation)
        .where(Confirmation.id == confirmation.id, Confirmation.used_at.is_(None))
        .values(used_at=now)
    )
    if claimed.rowcount != 1:
        raise DomainError("CONFIRMATION_USED", "This confirmation id was already used. Preview again.")

    reasons = _second_ask_reasons(out)
    if reasons and not confirmation.is_second_ask:
        second = _issue(db, user, cart, out, second=True)
        return PlaceOrderResult(
            result="second_confirmation_required",
            confirmation_id=second.id,
            reasons=reasons,
            message=f"NOT PLACED. {' '.join(reasons)} Ask the user to confirm again. "
            "Only if they say yes, call place_order with this new confirmation_id.",
        )

    order = Order(
        user_id=user.id,
        confirmation_id=confirmation.id,
        restaurant=cart.restaurant,
        items=[line.model_dump() for line in out.items],
        total=out.total,
        discount=out.discount,
        address=user.address,
        eta_minutes=_eta(user, cart),
        placed_at=now,
    )
    db.add(order)
    if isinstance(cart, GroupOrder):
        cart.order = order  # keeps who chose what, so everyone can still see their share
    else:
        carts.clear(cart)
    # Bills shown earlier must not order the same food again later.
    db.execute(
        update(Confirmation)
        .where(Confirmation.user_id == user.id, Confirmation.used_at.is_(None))
        .values(used_at=now)
    )
    db.flush()
    return PlaceOrderResult(result="order_placed", order=order_out(order), message="Order placed.")


def order_out(order: Order) -> OrderOut:
    status = status_at(order, utcnow())
    return OrderOut(
        order_id=order.id,
        status=status,
        restaurant_name=order.restaurant.name,
        items=order.items,
        discount=order.discount,
        total=order.total,
        delivery_address=order.address,
        eta_minutes=order.eta_minutes,
        placed_at=order.placed_at,
        can_cancel=status in CANCELLABLE,
    )


def _find(db: Session, user: User, order_id: str | None) -> Order:
    stmt = select(Order).where(Order.user_id == user.id).order_by(Order.placed_at.desc()).limit(1)
    if order_id is not None:
        stmt = stmt.where(Order.id == order_id)
    order = db.scalar(stmt)
    if order is None:
        raise DomainError("ORDER_NOT_FOUND", "No matching order for this user.")
    return order


def track(db: Session, user: User, order_id: str | None = None) -> OrderOut:
    return order_out(_find(db, user, order_id))


def cancel(db: Session, user: User, order_id: str) -> OrderOut:
    order = _find(db, user, order_id)
    now = utcnow()
    status = status_at(order, now)
    cancelled = db.execute(
        update(Order)
        .where(Order.id == order.id, Order.cancelled_at.is_(None), Order.placed_at > now - CANCEL_WINDOW)
        .values(cancelled_at=now)
    )
    if cancelled.rowcount != 1:
        raise DomainError("CANNOT_CANCEL", f"This order is {status} and can no longer be cancelled.")
    db.refresh(order)
    return order_out(order)


def list_orders(db: Session, user: User, limit: int = 20) -> list[OrderOut]:
    """The user's orders, newest first."""
    stmt = (
        select(Order)
        .where(Order.user_id == user.id)
        .options(selectinload(Order.restaurant))
        .order_by(Order.placed_at.desc())
        .limit(limit)
    )
    return [order_out(order) for order in db.scalars(stmt)]

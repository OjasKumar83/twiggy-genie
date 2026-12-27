"""The cart: one restaurant at a time, and every dish is checked for safety before it goes in."""

from collections import Counter

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from app.db.models import Basket, Cart, CartItem, Dish, User
from app.domain import guardrails, offers
from app.domain.errors import DomainError
from app.domain.schemas import CartLine, CartOfferOut, CartOut

MAX_QUANTITY = 50
_WITH_DISHES = (joinedload(Cart.restaurant), selectinload(Cart.items).joinedload(CartItem.dish))


def _lock(db: Session, user: User) -> bool:
    """Lock the cart row until commit. A no-op UPDATE locks on SQLite too, which ignores FOR UPDATE."""
    stmt = update(Cart).where(Cart.user_id == user.id).values(user_id=user.id)
    return db.execute(stmt, execution_options={"synchronize_session": False}).rowcount == 1


def load_cart(db: Session, user: User) -> Cart:
    """Get or create the user's cart, locked so that simultaneous requests take turns."""
    if not _lock(db, user):
        try:
            with db.begin_nested():
                db.add(Cart(user_id=user.id))
        except IntegrityError:
            pass  # another request created it first
        _lock(db, user)
    return db.get_one(Cart, user.id, populate_existing=True, options=_WITH_DISHES)


def view(db: Session, user: User) -> CartOut:
    """Look without locking, so reading a cart never waits for anything."""
    return to_out(db.get(Cart, user.id, options=_WITH_DISHES) or Cart(user_id=user.id))


def line_out(dish: Dish, quantity: int) -> CartLine:
    return CartLine(
        dish_id=dish.id,
        name=dish.name,
        unit_price=dish.price,
        quantity=quantity,
        line_total=dish.price * quantity,
        spice_level=dish.spice_level,
        allergens=dish.allergens,
    )


def to_out(cart: Basket) -> CartOut:
    counts: Counter[str] = Counter()  # in a group, several people may want the same dish
    for i in cart.items:
        counts[i.dish_id] += i.quantity
    dishes = {i.dish_id: i.dish for i in cart.items}
    lines = [line_out(dishes[dish_id], quantity) for dish_id, quantity in counts.items()]
    subtotal = sum(line.line_total for line in lines)
    discount = offers.discount(cart, subtotal)
    return CartOut(
        restaurant_id=cart.restaurant_id,
        restaurant_name=cart.restaurant.name if cart.restaurant else None,
        items=lines,
        subtotal=subtotal,
        discount=discount,
        total=subtotal - discount,
    )


def check_quantity(quantity: int, minimum: int) -> None:
    if not minimum <= quantity <= MAX_QUANTITY:
        raise DomainError("INVALID_QUANTITY", f"Quantity must be between {minimum} and {MAX_QUANTITY}.")


def add_item(db: Session, user: User, dish_id: str, quantity: int = 1, replace_cart: bool = False) -> CartOut:
    check_quantity(quantity, 1)
    dish = db.get(Dish, dish_id.strip().upper())
    if dish is None:
        raise DomainError("DISH_NOT_FOUND", f"No dish has the id {dish_id!r}.")
    guardrails.assert_safe(user, dish)
    guardrails.assert_open(dish.restaurant)

    cart = load_cart(db, user)
    if cart.items and cart.restaurant_id != dish.restaurant_id:
        if not replace_cart:
            raise DomainError(
                "DIFFERENT_RESTAURANT",
                f"The cart has items from {cart.restaurant.name}. An order can only come from one "
                "restaurant. Ask the user, then retry with replace_cart=true to start over.",
            )
        cart.items.clear()
        db.flush()
    if cart.restaurant_id != dish.restaurant_id:
        cart.offer_applied = False  # an offer belongs to one restaurant
    cart.restaurant = dish.restaurant
    item = next((i for i in cart.items if i.dish_id == dish.id), None)
    if item:
        check_quantity(item.quantity + quantity, 1)
        item.quantity += quantity
    else:
        cart.items.append(CartItem(dish=dish, quantity=quantity))
    db.flush()
    return to_out(cart)


def set_quantity(db: Session, user: User, dish_id: str, quantity: int) -> CartOut:
    """Set an exact quantity for a dish already in the cart; 0 removes it."""
    check_quantity(quantity, 0)
    cart = load_cart(db, user)
    item = next((i for i in cart.items if i.dish_id == dish_id.strip().upper()), None)
    if item is None:
        raise DomainError("NOT_IN_CART", f"{dish_id!r} is not in the cart.")
    if quantity:
        item.quantity = quantity
    else:
        cart.items.remove(item)
        if not cart.items:
            cart.restaurant = None
    db.flush()
    return to_out(cart)


def get_offer(db: Session, user: User) -> CartOfferOut | None:
    cart = db.get(Cart, user.id, options=_WITH_DISHES)
    return cart and offers.describe(cart, to_out(cart).subtotal)


def set_offer(db: Session, user: User, applied: bool) -> CartOut:
    cart = load_cart(db, user)
    offers.set_applied(cart, to_out(cart).subtotal, applied)
    db.flush()
    return to_out(cart)


def clear(cart: Cart) -> None:
    cart.items.clear()
    cart.restaurant = None

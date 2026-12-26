"""One offer per restaurant. The user applies it with a tap; code works out what it is worth.

Offers are our own addition, not part of the dataset. MCP totals stay at menu prices until one is applied.
"""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Basket, Restaurant, User
from app.domain.errors import DomainError
from app.domain.schemas import CartOfferOut, OfferOut


@dataclass(frozen=True)
class Offer:
    title: str
    min_subtotal: int
    max_saving: int
    percent: int = 100  # 100 means a flat amount: the saving is always max_saving

    def saving(self, subtotal: int) -> int:
        """Whole rupees off, never more than the food costs."""
        if subtotal < self.min_subtotal:
            return 0
        return min(subtotal * self.percent // 100, self.max_saving)


OFFERS = (
    Offer("20% off above ₹199, up to ₹100", min_subtotal=199, max_saving=100, percent=20),
    Offer("₹75 off above ₹399", min_subtotal=399, max_saving=75),
    Offer("10% off, up to ₹150", min_subtotal=0, max_saving=150, percent=10),
)


def for_restaurant(restaurant_id: str) -> Offer:
    # The dataset deals restaurants out to six cities in turn, so step once per round of six. Using the
    # number alone would give every restaurant in a city the same offer.
    return OFFERS[(int(restaurant_id.removeprefix("R")) // 6 + 1) % len(OFFERS)]


def discount(cart: Basket, subtotal: int) -> int:
    """What the applied offer takes off now. An offer below its minimum waits, worth nothing."""
    if not cart.offer_applied or cart.restaurant_id is None:
        return 0
    return for_restaurant(cart.restaurant_id).saving(subtotal)


def describe(cart: Basket, subtotal: int) -> CartOfferOut | None:
    if not cart.items or cart.restaurant_id is None:
        return None
    offer = for_restaurant(cart.restaurant_id)
    return CartOfferOut(
        restaurant_id=cart.restaurant_id,
        title=offer.title,
        min_subtotal=offer.min_subtotal,
        applied=cart.offer_applied,
        saving=offer.saving(subtotal),
        add_more=max(0, offer.min_subtotal - subtotal),
    )


def set_applied(cart: Basket, subtotal: int, applied: bool) -> None:
    if applied:
        if not cart.items or cart.restaurant_id is None:
            raise DomainError("CART_EMPTY", "The cart is empty. Add a dish first.")
        missing = for_restaurant(cart.restaurant_id).min_subtotal - subtotal
        if missing > 0:
            raise DomainError("OFFER_MINIMUM", f"Add ₹{missing} more to use this offer.")
    cart.offer_applied = applied


def in_city(db: Session, user: User) -> list[OfferOut]:
    ids = db.scalars(select(Restaurant.id).where(Restaurant.city == user.city).order_by(Restaurant.id))
    offers = ((i, for_restaurant(i)) for i in ids)
    return [OfferOut(restaurant_id=i, title=o.title, min_subtotal=o.min_subtotal) for i, o in offers]

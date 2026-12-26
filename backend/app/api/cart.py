from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.api.deps import CurrentUser, Db
from app.domain import cart, offers, ordering
from app.domain.schemas import CartOfferOut, CartOut, OfferOut, PreviewResult

router = APIRouter(prefix="/api", tags=["cart"])


class AddItemIn(BaseModel):
    dish_id: str = Field(max_length=16)
    quantity: int = 1
    replace_cart: bool = False


class QuantityIn(BaseModel):
    quantity: int


class PreviewIn(BaseModel):
    max_total: int | None = Field(default=None, ge=0)


@router.get("/cart")
def view_cart(user: CurrentUser, db: Db) -> CartOut:
    return cart.to_out(cart.load_cart(db, user))


@router.post("/cart/items")
def add_item(body: AddItemIn, user: CurrentUser, db: Db) -> CartOut:
    return cart.add_item(db, user, body.dish_id, body.quantity, body.replace_cart)


@router.patch("/cart/items/{dish_id}")
def set_quantity(dish_id: str, body: QuantityIn, user: CurrentUser, db: Db) -> CartOut:
    return cart.set_quantity(db, user, dish_id, body.quantity)


@router.get("/offers")
def list_offers(user: CurrentUser, db: Db) -> list[OfferOut]:
    return offers.in_city(db, user)


@router.get("/cart/offer")
def get_offer(user: CurrentUser, db: Db) -> CartOfferOut | None:
    return cart.get_offer(db, user)


@router.post("/cart/offer")
def apply_offer(user: CurrentUser, db: Db) -> CartOut:
    return cart.set_offer(db, user, applied=True)


@router.delete("/cart/offer")
def remove_offer(user: CurrentUser, db: Db) -> CartOut:
    return cart.set_offer(db, user, applied=False)


@router.post("/cart/preview")
def preview(user: CurrentUser, db: Db, body: PreviewIn | None = None) -> PreviewResult:
    return ordering.preview(db, user, body.max_total if body else None)

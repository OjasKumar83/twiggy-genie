from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.api.deps import CurrentUser, Db
from app.domain import cart, ordering
from app.domain.schemas import CartOut, PreviewResult

router = APIRouter(prefix="/api/cart", tags=["cart"])


class AddItemIn(BaseModel):
    dish_id: str = Field(max_length=16)
    quantity: int = 1
    replace_cart: bool = False


class QuantityIn(BaseModel):
    quantity: int


class PreviewIn(BaseModel):
    max_total: int | None = Field(default=None, ge=0)


@router.get("")
def view_cart(user: CurrentUser, db: Db) -> CartOut:
    return cart.to_out(cart.load_cart(db, user))


@router.post("/items")
def add_item(body: AddItemIn, user: CurrentUser, db: Db) -> CartOut:
    return cart.add_item(db, user, body.dish_id, body.quantity, body.replace_cart)


@router.patch("/items/{dish_id}")
def set_quantity(dish_id: str, body: QuantityIn, user: CurrentUser, db: Db) -> CartOut:
    return cart.set_quantity(db, user, dish_id, body.quantity)


@router.post("/preview")
def preview(user: CurrentUser, db: Db, body: PreviewIn | None = None) -> PreviewResult:
    return ordering.preview(db, user, body.max_total if body else None)

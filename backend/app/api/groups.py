"""Group orders over HTTP. Whoever has the link and is signed in can look and add their own dishes."""

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.api.deps import CurrentUser, Db
from app.domain import groups, ordering
from app.domain.schemas import GroupOut, PreviewResult

router = APIRouter(prefix="/groups", tags=["group orders"])


class StartIn(BaseModel):
    restaurant_id: str | None = Field(
        None, max_length=16, description="Leave out to use the cart's restaurant"
    )


class MyQuantityIn(BaseModel):
    quantity: int


@router.post("")
def start(body: StartIn, user: CurrentUser, db: Db) -> GroupOut:
    return groups.to_out(groups.start(db, user, body.restaurant_id), user)


@router.get("")
def list_open(user: CurrentUser, db: Db) -> list[GroupOut]:
    return [groups.to_out(group, user) for group in groups.list_open(db, user)]


@router.get("/{group_id}")
def view(group_id: str, user: CurrentUser, db: Db) -> GroupOut:
    return groups.to_out(groups.get(db, group_id), user)


@router.put("/{group_id}/dishes/{dish_id}")
def set_my_quantity(group_id: str, dish_id: str, body: MyQuantityIn, user: CurrentUser, db: Db) -> GroupOut:
    return groups.to_out(groups.set_quantity(db, user, group_id, dish_id, body.quantity), user)


@router.delete("/{group_id}/lines/{line_id}")
def remove_line(group_id: str, line_id: int, user: CurrentUser, db: Db) -> GroupOut:
    return groups.to_out(groups.remove_line(db, user, group_id, line_id), user)


@router.post("/{group_id}/offer")
def apply_offer(group_id: str, user: CurrentUser, db: Db) -> GroupOut:
    return groups.to_out(groups.set_offer(db, user, group_id, applied=True), user)


@router.delete("/{group_id}/offer")
def remove_offer(group_id: str, user: CurrentUser, db: Db) -> GroupOut:
    return groups.to_out(groups.set_offer(db, user, group_id, applied=False), user)


@router.post("/{group_id}/preview")
def preview(group_id: str, user: CurrentUser, db: Db) -> PreviewResult:
    """The host's bill. Its confirmation id goes to POST /orders, like any other."""
    return ordering.preview(db, user, group_id=group_id)


@router.delete("/{group_id}", status_code=204)
def close(group_id: str, user: CurrentUser, db: Db) -> None:
    groups.close(db, user, group_id)

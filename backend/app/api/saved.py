from fastapi import APIRouter

from app.api.deps import CurrentUser, Db
from app.domain import saved
from app.domain.schemas import SavedDishOut

router = APIRouter(prefix="/api/saved", tags=["saved"])


@router.get("")
def list_saved(user: CurrentUser, db: Db) -> list[SavedDishOut]:
    return saved.list_saved(db, user)


@router.put("/{dish_id}", status_code=204)
def save(dish_id: str, user: CurrentUser, db: Db) -> None:
    saved.save(db, user, dish_id)


@router.delete("/{dish_id}", status_code=204)
def unsave(dish_id: str, user: CurrentUser, db: Db) -> None:
    saved.unsave(db, user, dish_id)

"""Dishes a user has saved with the heart."""

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.db.models import Dish, Restaurant, SavedDish, User
from app.domain import guardrails
from app.domain.catalog import dish_out
from app.domain.delivery import travel_minutes
from app.domain.errors import DomainError
from app.domain.schemas import SavedDishOut


def list_saved(db: Session, user: User) -> list[SavedDishOut]:
    """Newest first. Dishes that no longer suit the profile or city are left out, not deleted."""
    stmt = (
        select(Dish)
        .join(SavedDish, SavedDish.dish_id == Dish.id)
        .join(Dish.restaurant)
        .where(SavedDish.user_id == user.id, Restaurant.city == user.city)
        .options(joinedload(Dish.restaurant))
        .order_by(SavedDish.saved_at.desc())
    )
    return [
        SavedDishOut(
            **dish_out(d, travel_minutes(user, d.restaurant)).model_dump(),
            restaurant_id=d.restaurant_id,
            restaurant_name=d.restaurant.name,
            is_open=d.restaurant.is_open,
        )
        for d in db.scalars(stmt)
        if guardrails.is_safe(user, d)
    ]


def save(db: Session, user: User, dish_id: str) -> None:
    dish = db.get(Dish, dish_id.strip().upper())
    if dish is None:
        raise DomainError("DISH_NOT_FOUND", f"No dish has the id {dish_id!r}.")
    guardrails.assert_safe(user, dish)
    try:
        with db.begin_nested():
            db.add(SavedDish(user_id=user.id, dish_id=dish.id))
    except IntegrityError:
        pass  # already saved


def unsave(db: Session, user: User, dish_id: str) -> None:
    db.execute(
        delete(SavedDish).where(SavedDish.user_id == user.id, SavedDish.dish_id == dish_id.strip().upper())
    )

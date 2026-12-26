"""Create tables and load the dataset. Safe to run repeatedly: python -m app.db.seed"""

import json

from sqlalchemy import func, select

from app.config import BACKEND_DIR
from app.db.models import Base, Dish, Restaurant
from app.db.session import get_engine, session_scope


def seed() -> None:
    Base.metadata.create_all(get_engine())
    with session_scope() as db:
        if db.scalar(select(func.count()).select_from(Restaurant)):
            return
        data = BACKEND_DIR / "data"
        for row in json.loads((data / "restaurants.json").read_text("utf-8")):
            db.add(Restaurant(raw_description=row.pop("description"), **row))
        db.flush()
        db.add_all(Dish(**row) for row in json.loads((data / "dishes.json").read_text("utf-8")))


if __name__ == "__main__":
    seed()

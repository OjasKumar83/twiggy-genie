"""Every restaurant and dish, kept in memory for browsing.

Menus are read far more often than they change, so searching must not load thousands of rows each time. A copy
may be up to a minute old. That is safe, because adding, previewing and placing always read the database.
"""

import threading
import time
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import defer, selectinload

from app.db.models import Dish, Restaurant
from app.db.session import session_scope

FRESH_SECONDS = 60


@dataclass
class _Menus:
    by_city: dict[str, list[Restaurant]] = field(default_factory=dict)
    restaurants: dict[str, Restaurant] = field(default_factory=dict)
    dishes: dict[str, tuple[Dish, Restaurant]] = field(default_factory=dict)
    read_at: float = -FRESH_SECONDS


_current = _Menus()
_reading = threading.Lock()


def _read() -> _Menus:
    menus = _Menus(read_at=time.monotonic())
    with session_scope() as db:
        # The original descriptions hold planted instructions, so they are not even loaded.
        untrusted = defer(Restaurant.raw_description, raiseload=True)
        stmt = select(Restaurant).options(untrusted, selectinload(Restaurant.dishes)).order_by(Restaurant.id)
        for r in db.scalars(stmt):
            menus.by_city.setdefault(r.city, []).append(r)
            menus.restaurants[r.id] = r
            menus.dishes |= {d.id: (d, r) for d in r.dishes}
    return menus


def _menus() -> _Menus:
    global _current  # noqa: PLW0603 (one shared copy, swapped as a whole)
    if time.monotonic() - _current.read_at < FRESH_SECONDS:
        return _current
    # One request reads them again. The others use the old copy meanwhile, unless there is none yet.
    if _reading.acquire(blocking=not _current.restaurants):
        try:
            if time.monotonic() - _current.read_at >= FRESH_SECONDS:
                _current = _read()
        finally:
            _reading.release()
    return _current


def warm_up() -> None:
    """Read them before the first visitor comes."""
    _menus()


def in_city(city: str) -> list[Restaurant]:
    return _menus().by_city.get(city, [])


def restaurant(restaurant_id: str) -> Restaurant | None:
    return _menus().restaurants.get(restaurant_id)


def dish(dish_id: str) -> tuple[Dish, Restaurant] | None:
    return _menus().dishes.get(dish_id)

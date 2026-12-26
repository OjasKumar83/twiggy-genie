"""Order-status simulator.

Status is a pure function of time since the order was placed. There is no background worker, so a
restart or deploy can never leave an order stuck.
"""

from datetime import datetime, timedelta

from app.db.models import Order, utcnow
from app.domain.schemas import OrderStatus

# Seconds after placing at which each status begins (compressed so a demo finishes in minutes).
TIMELINE: tuple[tuple[int, OrderStatus], ...] = (
    (0, "PLACED"),
    (30, "ACCEPTED"),
    (90, "PREPARING"),
    (150, "OUT_FOR_DELIVERY"),
    (240, "DELIVERED"),
)
CANCELLABLE: frozenset[OrderStatus] = frozenset({"PLACED", "ACCEPTED"})
CANCEL_WINDOW = timedelta(seconds=next(s for s, status in TIMELINE if status == "PREPARING"))


def status_at(order: Order, now: datetime) -> OrderStatus:
    if order.cancelled_at:
        return "CANCELLED"
    elapsed = (now - order.placed_at).total_seconds()
    return next((status for start, status in reversed(TIMELINE) if elapsed >= start), "PLACED")


def seconds_to_next_status(placed_at: datetime) -> float:
    elapsed = (utcnow() - placed_at).total_seconds()
    return next((start - elapsed for start, _ in TIMELINE if start > elapsed), 0.0)

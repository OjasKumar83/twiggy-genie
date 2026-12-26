from collections.abc import AsyncIterator
from typing import Annotated

import anyio
from anyio import to_thread
from fastapi import APIRouter, Depends
from fastapi.sse import EventSourceResponse
from pydantic import BaseModel, Field

from app.api.deps import CurrentUser, Db
from app.db.models import User
from app.db.session import session_scope
from app.domain import ordering
from app.domain.lifecycle import seconds_to_next_status
from app.domain.schemas import OrderOut, PlaceOrderResult

router = APIRouter(prefix="/orders", tags=["orders"])

CHECK_SECONDS = 3.0  # how soon a cancellation on another screen shows up
FINAL_STATUSES = ("DELIVERED", "CANCELLED")


class PlaceOrderIn(BaseModel):
    confirmation_id: str = Field(max_length=100)


@router.post("")
def place_order(body: PlaceOrderIn, user: CurrentUser, db: Db) -> PlaceOrderResult:
    return ordering.place(db, user, body.confirmation_id)


@router.get("")
def list_orders(user: CurrentUser, db: Db) -> list[OrderOut]:
    return ordering.list_orders(db, user)


def owned_order(order_id: str, user: CurrentUser, db: Db) -> OrderOut:
    return ordering.track(db, user, order_id)


OwnedOrder = Annotated[OrderOut, Depends(owned_order)]


@router.get("/{order_id}")
def get_order(order: OwnedOrder) -> OrderOut:
    return order


@router.post("/{order_id}/cancel")
def cancel_order(order_id: str, user: CurrentUser, db: Db) -> OrderOut:
    return ordering.cancel(db, user, order_id)


def _reload(user: User, order_id: str) -> OrderOut:
    with session_scope() as db:
        return ordering.track(db, user, order_id)


@router.get("/{order_id}/events", response_class=EventSourceResponse)
async def order_events(order: OwnedOrder, user: CurrentUser) -> AsyncIterator[OrderOut]:
    """Send the order now and on each status change. FastAPI adds a comment after 15 idle seconds."""
    # OwnedOrder is resolved before the response starts, so a wrong owner gets a 404, and the request's
    # transaction is closed by then. Each poll below opens its own short one in a worker thread.
    yield order
    status = order.status
    while status not in FINAL_STATUSES:
        # The clock alone decides the next status, so be on time, and look now and then for a cancellation.
        await anyio.sleep(min(CHECK_SECONDS, seconds_to_next_status(order.placed_at) + 0.05))
        latest = await to_thread.run_sync(_reload, user, order.order_id)
        if latest.status != status:
            status = latest.status
            yield latest

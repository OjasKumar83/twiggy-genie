"""Genie over HTTP: one streamed reply per message."""

import asyncio
import logging
from collections.abc import AsyncIterator
from typing import Annotated

from anyio import to_thread
from fastapi import APIRouter, Depends
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel, Field, StringConstraints

from app.agent import chips, llm
from app.agent import state as memory
from app.agent.graph import Event, run_turn, summarise
from app.api.deps import CurrentUser
from app.api.rate_limit import Window
from app.config import get_settings
from app.db.models import User

router = APIRouter(prefix="/chat", tags=["chat"])
log = logging.getLogger(__name__)
_sent = Window(60)
_busy: set[str] = set()
_running: set[asyncio.Task] = set()  # asyncio keeps only weak references to tasks


class MessageIn(BaseModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]
    dish_id: str | None = Field(None, max_length=20, description="Set when the user tapped a dish card")


class MessageOut(BaseModel):
    role: str
    text: str
    options: list[dict] = []
    order: dict | None = None


class MemoryOut(BaseModel):
    """What Genie keeps in mind, shown to the user so nothing is hidden."""

    limit: int | None
    avoid: list[str]
    notes: list[str]


class HistoryOut(BaseModel):
    messages: list[MessageOut]
    preview: dict | None = None  # the bill still waiting for a yes, so a reload can show it again
    suggestions: list[str]
    memory: MemoryOut


async def _run(user: User, body: MessageIn, events: asyncio.Queue[Event | None]) -> None:
    try:
        async for event in run_turn(user, body.message, body.dish_id):
            events.put_nowait(event)
    except Exception:
        log.exception("Genie turn failed")
        events.put_nowait(
            ("error", {"message": "Something went wrong. Your cart is safe. Please try again."})
        )
        events.put_nowait(("done", {}))
    finally:
        _busy.discard(user.id)
        events.put_nowait(None)
    try:
        await summarise(user.id)
    except llm.LLMError:
        log.warning("Could not summarise the chat; it will be tried again after the next message")


def within_limit(user: CurrentUser) -> None:
    """One user must not use up the model's request limit for everybody."""
    _sent.use((user.id,), get_settings().chat_messages_per_minute)


@router.post("", response_class=EventSourceResponse, dependencies=[Depends(within_limit)])
async def send(body: MessageIn, user: CurrentUser) -> AsyncIterator[ServerSentEvent]:
    if user.id in _busy:
        yield ServerSentEvent(event="error", data={"message": "Genie is still answering your last message."})
        yield ServerSentEvent(event="done", data={})
        return
    # The turn runs in its own task and always finishes, even if the browser goes away midway. Otherwise an
    # order could be placed without the conversation remembering it.
    events: asyncio.Queue[Event | None] = asyncio.Queue()
    _busy.add(user.id)
    task = asyncio.create_task(_run(user, body, events))
    _running.add(task)
    task.add_done_callback(_running.discard)
    while (event := await events.get()) is not None:
        yield ServerSentEvent(event=event[0], data=event[1])


@router.get("")
async def history(user: CurrentUser) -> HistoryOut:
    saved = await to_thread.run_sync(memory.load, user.id)
    usual = [] if saved["messages"] else await to_thread.run_sync(memory.usual_orders, user)
    return HistoryOut(
        messages=saved["messages"],
        preview=saved["bill"] and saved["bill"]["preview"],
        suggestions=saved["suggestions"] or chips.to_begin(usual),
        memory={k: saved[k] for k in ("limit", "avoid", "notes")},
    )


@router.delete("", status_code=204)
async def start_over(user: CurrentUser) -> None:
    await to_thread.run_sync(memory.clear, user.id)

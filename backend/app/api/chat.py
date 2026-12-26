"""Genie over HTTP: one streamed reply per message."""

import asyncio
import logging
from collections.abc import AsyncIterator
from typing import Annotated

from anyio import to_thread
from fastapi import APIRouter
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel, StringConstraints

from app.agent import memory
from app.agent.loop import Event, Turn
from app.api.deps import CurrentUser

router = APIRouter(prefix="/api/chat", tags=["chat"])
log = logging.getLogger(__name__)
_busy: set[str] = set()
_running: set[asyncio.Task] = set()  # asyncio keeps only weak references to tasks


class MessageIn(BaseModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class MessageOut(BaseModel):
    role: str
    text: str


class HistoryOut(BaseModel):
    messages: list[MessageOut]
    preview: dict | None = None  # the bill still waiting for a yes, so a reload can show it again


async def _run(turn: Turn, events: asyncio.Queue[Event | None]) -> None:
    try:
        async for event in turn.run():
            events.put_nowait(event)
    except Exception:
        log.exception("Genie turn failed")
        events.put_nowait(
            ("error", {"message": "Something went wrong. Your cart is safe. Please try again."})
        )
        events.put_nowait(("done", {}))
    finally:
        _busy.discard(turn.user.id)
        events.put_nowait(None)


@router.post("", response_class=EventSourceResponse)
async def send(body: MessageIn, user: CurrentUser) -> AsyncIterator[ServerSentEvent]:
    if user.id in _busy:
        yield ServerSentEvent(event="error", data={"message": "Genie is still answering your last message."})
        yield ServerSentEvent(event="done", data={})
        return
    # The turn runs in its own task and always finishes, even if the browser goes away midway. Otherwise an
    # order could be placed without the conversation remembering it.
    events: asyncio.Queue[Event | None] = asyncio.Queue()
    _busy.add(user.id)
    task = asyncio.create_task(_run(Turn(user, body.message), events))
    _running.add(task)
    task.add_done_callback(_running.discard)
    while (event := await events.get()) is not None:
        yield ServerSentEvent(event=event[0], data=event[1])


@router.get("")
async def history(user: CurrentUser) -> HistoryOut:
    saved = await to_thread.run_sync(memory.load, user.id)
    return HistoryOut(
        preview=saved.pending and saved.pending["preview"],
        messages=[
            MessageOut(role=m["role"], text=m["content"])
            for m in saved.messages
            if m["role"] in ("user", "assistant") and m["content"]
        ],
    )


@router.delete("", status_code=204)
async def start_over(user: CurrentUser) -> None:
    await to_thread.run_sync(memory.clear, user.id)

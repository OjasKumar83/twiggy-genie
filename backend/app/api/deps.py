"""One database transaction per request, and the signed-in website user."""

from collections.abc import AsyncIterator, Iterator
from typing import Annotated

import anyio
from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.db.models import User
from app.db.session import session_scope
from app.domain import accounts
from app.domain.errors import DomainError

SESSION_COOKIE = "twiggy_session"

# The user lookup and the route run on separate worker threads while their transaction holds one
# connection. Uncapped, a burst fills every thread with requests waiting for a connection, and those
# holding one get no thread to finish on. Keep this below the pool's 15; the rest is for MCP and polling.
_db_slots = anyio.Semaphore(10)


async def _db_slot() -> AsyncIterator[None]:
    async with _db_slots:  # waits on the event loop, not in a thread
        yield


def get_db(_: Annotated[None, Depends(_db_slot, scope="function")]) -> Iterator[Session]:
    with session_scope() as db:
        yield db


# "function" scope commits before the response is sent. The default scope would commit after it, so a
# client could be told of success for a write that then fails.
Db = Annotated[Session, Depends(get_db, scope="function")]


def current_user(request: Request, db: Db) -> User:
    scheme, _, bearer = request.headers.get("authorization", "").partition(" ")
    token = bearer.strip() if scheme.lower() == "bearer" else request.cookies.get(SESSION_COOKIE)
    user = accounts.user_from_token(db, token, "twiggy-web") if token else None
    if user is None:
        raise DomainError("UNAUTHENTICATED", "Sign in to continue.")
    return user


CurrentUser = Annotated[User, Depends(current_user)]

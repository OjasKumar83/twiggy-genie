"""One database transaction per request, and the signed-in website user."""

from collections.abc import AsyncIterator, Iterator
from typing import Annotated
from urllib.parse import urlsplit

import anyio
from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.config import get_settings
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


_password_slots = anyio.Semaphore(2)


async def password_slot() -> AsyncIterator[None]:
    """Checking a password is slow on purpose, so in a rush these requests queue here, not before everyone."""
    async with _password_slots:
        yield


def get_db(_: Annotated[None, Depends(_db_slot, scope="function")]) -> Iterator[Session]:
    with session_scope() as db:
        yield db


# "function" scope commits before the response is sent. The default scope would commit after it, so a
# client could be told of success for a write that then fails.
Db = Annotated[Session, Depends(get_db, scope="function")]


def trusted_origin(request: Request) -> None:
    """Stop another website from acting with the user's cookie (CSRF).

    Browsers always say which site a change comes from. Scripts and apps send no Origin, and have no cookie to
    abuse either.
    """
    origin = request.headers.get("origin")
    if request.method in ("GET", "HEAD", "OPTIONS") or origin is None:
        return
    settings = get_settings()
    ours = {*settings.allowed_origins, settings.public_base_url}
    if origin not in ours and urlsplit(origin).netloc != request.headers.get("host"):
        raise DomainError("UNTRUSTED_ORIGIN", "This website is not allowed to use Twiggy.")


def session_token(request: Request) -> str | None:
    """The JWT: from the Authorization header, or else from our HttpOnly cookie."""
    scheme, _, bearer = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() == "bearer":
        return bearer.strip()
    trusted_origin(request)
    return request.cookies.get(SESSION_COOKIE)


def current_user(request: Request, db: Db) -> User:
    token = session_token(request)
    user = accounts.user_from_token(db, token, "twiggy-web") if token else None
    if user is None:
        raise DomainError("UNAUTHENTICATED", "Sign in to continue.")
    return user


CurrentUser = Annotated[User, Depends(current_user)]


def signed_in(request: Request) -> str:
    """The user's id, for routes that then wait on others: the database connection is given back first."""
    with session_scope() as db:
        return current_user(request, db).id

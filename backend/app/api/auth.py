"""Website accounts: signup, login, profile and the token for connecting an MCP client."""

from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy.exc import IntegrityError

from app.api import login_guard
from app.api.deps import SESSION_COOKIE, CurrentUser, Db, password_slot, session_token, trusted_origin
from app.api.rate_limit import Window, client_ip
from app.config import get_settings
from app.db.models import User
from app.domain import accounts
from app.domain.areas import AREAS
from app.domain.errors import DomainError

router = APIRouter(prefix="/auth", tags=["auth"])

_signups = Window(60 * 60)
OurPages = Depends(trusted_origin)
PasswordSlot = Depends(password_slot, scope="function")

Email = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"),
]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Address = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
ShortText = Annotated[str, StringConstraints(max_length=64)]
Allergens = Annotated[list[ShortText], Field(max_length=30)]
Budget = Annotated[int, Field(ge=0, le=1_000_000)]


class SignupIn(BaseModel):
    name: Name
    email: Email
    password: str = Field(min_length=8, max_length=128)
    diet: ShortText
    allergens: Allergens = Field(default_factory=list)
    city: ShortText
    address: Address | None = None
    budget: Budget | None = None


class LoginIn(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(max_length=128)


class ProfileIn(BaseModel):
    """Only the fields sent are changed. A null budget removes the budget."""

    name: Name | None = None
    diet: ShortText | None = None
    allergens: Allergens | None = None
    city: ShortText | None = None
    address: Address | None = None
    budget: Budget | None = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: str | None
    diet: str
    allergens: list[str]
    city: str
    address: str
    budget: int | None


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105 (the kind of token, not a secret)
    expires_in: int  # seconds


class McpTokenOut(BaseModel):
    token: str
    mcp_url: str


def _cookie_flags() -> dict:
    s = get_settings()
    return {"path": "/", "httponly": True, "samesite": s.cookie_samesite, "secure": s.cookie_secure}


def _session_ttl() -> timedelta:
    return timedelta(days=get_settings().session_days)


def _sign_in(response: Response, user: User) -> UserOut:
    token = accounts.issue_token(user, "twiggy-web", _session_ttl())
    max_age = int(_session_ttl().total_seconds())
    response.set_cookie(SESSION_COOKIE, token, max_age=max_age, **_cookie_flags())
    return UserOut.model_validate(user)


def _check_password(body: LoginIn, request: Request, db: Db) -> User:
    ip = client_ip(request)
    login_guard.check(ip, body.email)
    try:
        user = accounts.authenticate(db, body.email, body.password)
    except DomainError:
        login_guard.failed(ip, body.email)
        raise
    login_guard.succeeded(ip, body.email)
    return user


@router.post("/signup", status_code=201, dependencies=[OurPages, PasswordSlot])
def signup(body: SignupIn, request: Request, response: Response, db: Db) -> UserOut:
    _signups.use((client_ip(request),), get_settings().signups_per_hour)
    try:
        user = accounts.create_user(db, **body.model_dump())
    except IntegrityError:  # two signups with one email can both pass the domain's lookup
        raise DomainError("EMAIL_TAKEN", "An account with this email already exists.") from None
    return _sign_in(response, user)


@router.post("/login", dependencies=[OurPages, PasswordSlot])
def login(body: LoginIn, request: Request, response: Response, db: Db) -> UserOut:
    """Sign in with an HttpOnly cookie, which JavaScript cannot read. Best for a website."""
    return _sign_in(response, _check_password(body, request, db))


@router.post("/token", dependencies=[PasswordSlot])
def token(body: LoginIn, request: Request, db: Db) -> TokenOut:
    """Sign in with a bearer token, for a mobile app or a website that cannot use our cookie."""
    user = _check_password(body, request, db)
    return TokenOut(
        access_token=accounts.issue_token(user, "twiggy-web", _session_ttl()),
        expires_in=int(_session_ttl().total_seconds()),
    )


@router.get("/areas")
def areas() -> dict[str, list[str]]:
    """The areas we can measure delivery time from, for each city."""
    return {city: list(names) for city, names in AREAS.items()}


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, db: Db) -> None:
    """End this session for good: a copy of the token stops working too."""
    if token := session_token(request):
        accounts.end_token(db, token, "twiggy-web")
    response.delete_cookie(SESSION_COOKIE, **_cookie_flags())


@router.get("/me")
def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)


@router.patch("/me")
def update_me(body: ProfileIn, user: CurrentUser, db: Db) -> UserOut:
    changes = body.model_dump(exclude_unset=True)
    return UserOut.model_validate(accounts.update_profile(db, user, **changes))


@router.post("/mcp-token")
def mcp_token(user: CurrentUser) -> McpTokenOut:
    return McpTokenOut(
        token=accounts.issue_token(user, "twiggy-mcp", timedelta(days=get_settings().mcp_token_days)),
        mcp_url=get_settings().mcp_url,
    )


@router.post("/revoke-tokens")
def revoke_tokens(user: CurrentUser, response: Response, db: Db) -> UserOut:
    """Disconnect every AI app and sign out every other device. This browser stays signed in."""
    accounts.revoke_tokens(db, user)
    return _sign_in(response, user)

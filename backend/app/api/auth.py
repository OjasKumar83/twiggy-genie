"""Website accounts: signup, login, profile and the token for connecting an MCP client."""

from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy.exc import IntegrityError

from app.api import login_guard
from app.api.deps import SESSION_COOKIE, CurrentUser, Db
from app.config import get_settings
from app.db.models import User
from app.domain import accounts
from app.domain.areas import AREAS
from app.domain.errors import DomainError

router = APIRouter(prefix="/api/auth", tags=["auth"])

SESSION_TTL = timedelta(days=7)
MCP_TOKEN_TTL = timedelta(days=30)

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


class McpTokenOut(BaseModel):
    token: str
    mcp_url: str


def _cookie_flags() -> dict:
    secure = get_settings().public_base_url.startswith("https")
    return {"path": "/", "httponly": True, "samesite": "lax", "secure": secure}


def _sign_in(response: Response, user: User) -> UserOut:
    token = accounts.issue_token(user, "twiggy-web", SESSION_TTL)
    max_age = int(SESSION_TTL.total_seconds())
    response.set_cookie(SESSION_COOKIE, token, max_age=max_age, **_cookie_flags())
    return UserOut.model_validate(user)


@router.post("/signup", status_code=201)
def signup(body: SignupIn, response: Response, db: Db) -> UserOut:
    try:
        user = accounts.create_user(db, **body.model_dump())
    except IntegrityError:  # two signups with one email can both pass the domain's lookup
        raise DomainError("EMAIL_TAKEN", "An account with this email already exists.") from None
    return _sign_in(response, user)


@router.post("/login")
def login(body: LoginIn, request: Request, response: Response, db: Db) -> UserOut:
    ip = request.client.host if request.client else ""
    login_guard.check(ip, body.email)
    try:
        user = accounts.authenticate(db, body.email, body.password)
    except DomainError:
        login_guard.failed(ip, body.email)
        raise
    login_guard.succeeded(ip, body.email)
    return _sign_in(response, user)


@router.get("/areas")
def areas() -> dict[str, list[str]]:
    """The areas we can measure delivery time from, for each city."""
    return {city: list(names) for city, names in AREAS.items()}


@router.post("/logout", status_code=204)
def logout(response: Response) -> None:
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
        token=accounts.issue_token(user, "twiggy-mcp", MCP_TOKEN_TTL),
        mcp_url=f"{get_settings().public_base_url.rstrip('/')}/mcp",
    )


@router.post("/revoke-tokens")
def revoke_tokens(user: CurrentUser, response: Response, db: Db) -> UserOut:
    """Disconnect every AI app and sign out every other device. This browser stays signed in."""
    accounts.revoke_tokens(db, user)
    return _sign_in(response, user)

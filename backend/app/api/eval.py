from datetime import timedelta

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from app.api.rate_limit import Window, client_ip
from app.config import get_settings
from app.db.session import session_scope
from app.domain import accounts

router = APIRouter(prefix="/eval", tags=["eval"])
_created = Window(60 * 60)


class EvalProfile(BaseModel):
    diet: str
    allergens: list[str] = Field(default_factory=list, max_length=30)
    city: str
    budget: int | None = Field(default=None, ge=0)


class TokenOut(BaseModel):
    token: str


@router.post("/token")
def create_eval_token(profile: EvalProfile, request: Request) -> TokenOut:
    """Create a fresh, isolated user with this profile and return an MCP bearer token."""
    settings = get_settings()
    _created.use((client_ip(request),), settings.eval_tokens_per_hour)
    with session_scope() as db:
        user = accounts.create_user(db, name="Eval user", **profile.model_dump())
        return TokenOut(
            token=accounts.issue_token(user, "twiggy-mcp", timedelta(days=settings.eval_token_days))
        )

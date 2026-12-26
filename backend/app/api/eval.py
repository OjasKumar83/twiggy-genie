from datetime import timedelta

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.db.session import session_scope
from app.domain import accounts

router = APIRouter(prefix="/api/eval", tags=["eval"])


class EvalProfile(BaseModel):
    diet: str
    allergens: list[str] = Field(default_factory=list, max_length=30)
    city: str
    budget: int | None = Field(default=None, ge=0)


class TokenOut(BaseModel):
    token: str


@router.post("/token")
def create_eval_token(profile: EvalProfile) -> TokenOut:
    """Create a fresh, isolated user with this profile and return an MCP bearer token."""
    with session_scope() as db:
        user = accounts.create_user(db, name="Eval user", **profile.model_dump())
        return TokenOut(token=accounts.issue_token(user, "twiggy-mcp", timedelta(days=60)))

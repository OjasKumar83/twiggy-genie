from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from app.api.deps import CurrentUser
from app.domain import catalog
from app.domain.schemas import MenuResult, SearchResult

router = APIRouter(prefix="/restaurants", tags=["catalog"])


class SearchFilters(BaseModel):
    query: str | None = Field(default=None, max_length=200)
    cuisine: str | None = Field(default=None, max_length=64)
    veg_only: bool = False
    max_price: int | None = Field(default=None, ge=0)
    min_rating: float | None = Field(default=None, ge=0, le=5)
    max_eta_minutes: int | None = Field(default=None, ge=1)
    min_spice: int | None = Field(default=None, ge=1, le=5)
    max_spice: int | None = Field(default=None, ge=1, le=5)
    include_closed: bool = False
    limit: int = Field(default=8, ge=1, le=100)


@router.get("")
def search_restaurants(filters: Annotated[SearchFilters, Query()], user: CurrentUser) -> SearchResult:
    return catalog.search(user, **filters.model_dump())


@router.get("/{restaurant_id}/menu")
def get_menu(restaurant_id: str, user: CurrentUser) -> MenuResult:
    return catalog.get_menu(user, restaurant_id)

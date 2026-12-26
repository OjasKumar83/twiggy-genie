"""Typed results shared by the REST API and the MCP output schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

OrderStatus = Literal["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED"]


class DishOut(BaseModel):
    dish_id: str
    name: str
    price: int
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    rating: float
    prep_minutes: int
    eta_minutes: int


class RestaurantOut(BaseModel):
    restaurant_id: str
    name: str
    cuisine: str
    city: str
    summary: str
    rating: float
    price_band: int
    open_hours: str
    is_open: bool


class RestaurantMatch(RestaurantOut):
    matching_dishes: list[DishOut]
    total_matching_dishes: int


class SearchResult(BaseModel):
    restaurants: list[RestaurantMatch]
    total_restaurants: int
    # closest: similar dishes, not what was asked for. unsafe: it exists, but not for this diet or allergy.
    match: Literal["exact", "closest", "unsafe", "none"] = "exact"
    note: str | None = None


class MenuResult(BaseModel):
    restaurant: RestaurantOut
    dishes: list[DishOut]
    hidden_unsafe_dishes: int
    note: str | None = None


class CartLine(BaseModel):
    dish_id: str
    name: str
    unit_price: int
    quantity: int
    line_total: int
    spice_level: int | None = None
    allergens: list[str] = []


class CartOut(BaseModel):
    restaurant_id: str | None
    restaurant_name: str | None
    items: list[CartLine]
    subtotal: int
    discount: int = 0
    total: int
    currency: Literal["INR"] = "INR"


class OfferOut(BaseModel):
    restaurant_id: str
    title: str
    min_subtotal: int


class CartOfferOut(OfferOut):
    applied: bool
    saving: int
    add_more: int


class SavedDishOut(DishOut):
    restaurant_id: str
    restaurant_name: str
    is_open: bool


class GroupLine(CartLine):
    line_id: int


class GroupPerson(BaseModel):
    name: str
    is_you: bool
    is_host: bool
    items: list[GroupLine]
    subtotal: int
    share: int  # what this person owes the host, after the offer


class GroupOut(BaseModel):
    group_id: str
    link: str
    state: Literal["open", "ordered", "closed"]
    restaurant_id: str
    restaurant_name: str
    host_name: str
    is_host: bool
    closes_at: datetime
    people: list[GroupPerson]
    subtotal: int
    discount: int
    total: int
    offer: CartOfferOut | None
    order_id: str | None  # only the host sees it: the order shows a home address
    order_status: OrderStatus | None
    eta_minutes: int | None


class PreviewResult(BaseModel):
    confirmation_id: str
    expires_at: datetime
    cart: CartOut
    delivery_address: str
    eta_minutes: int
    warnings: list[str]
    next_step: str


class OrderOut(BaseModel):
    order_id: str
    status: OrderStatus
    restaurant_name: str
    items: list[CartLine]
    discount: int = 0
    total: int
    delivery_address: str
    eta_minutes: int
    placed_at: datetime
    can_cancel: bool


class PlaceOrderResult(BaseModel):
    result: Literal["order_placed", "second_confirmation_required"]
    order: OrderOut | None = None
    confirmation_id: str | None = None
    reasons: list[str] = []
    message: str

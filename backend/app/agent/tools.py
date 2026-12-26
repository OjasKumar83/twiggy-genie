"""Runs Genie's tool calls against the MCP server, with checks the model cannot skip."""

import json
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import timedelta
from types import SimpleNamespace

import httpx2
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client

from app.agent.memory import Memory
from app.config import get_settings
from app.db.models import User
from app.domain import accounts, guardrails, query

# place_order is missing on purpose: only our code can place an order (see gate.py).
MODEL_TOOLS = (
    "search_restaurants", "get_menu", "add_to_cart", "update_cart_item",
    "view_cart", "preview_order", "track_order", "cancel_order",
)  # fmt: skip
CART_TOOLS = ("add_to_cart", "update_cart_item")
_ALLERGIC = re.compile(r"\ballerg(?:ic|y)\s+(?:to\s+)?([a-z]+(?:\s+nuts?)?)")
_EACH = re.compile(r"\b(each|per|apiece)\b")


class ToolBox:
    def __init__(self, session: ClientSession, memory: Memory, message: str):
        self.session = session
        self.memory = memory
        self.message = message.lower()
        parsed = query.parse(message)
        said = parsed.avoid + guardrails.normalise_allergens(_ALLERGIC.findall(self.message))
        memory.avoid = sorted({*memory.avoid, *said})
        self.stated_limit = None if _EACH.search(self.message) else parsed.max_price
        self.may_replace_cart, memory.may_replace_cart = memory.may_replace_cart, False

    async def definitions(self) -> list[dict]:
        return [
            {
                "type": "function",
                "function": {"name": t.name, "description": t.description, "parameters": t.input_schema},
            }
            for t in (await self.session.list_tools()).tools
            if t.name in MODEL_TOOLS
        ]

    async def call(self, name: str, args: dict) -> tuple[bool, dict | str]:
        """Call the MCP server directly. Returns (ok, structured result or error text)."""
        result = await self.session.call_tool(name, args)
        if result.is_error:
            return False, result.content[0].text.removeprefix(f"Error executing tool {name}: ")
        return True, result.structured_content

    async def call_for_model(self, name: str, args: dict) -> tuple[bool, dict | str]:
        if name not in MODEL_TOOLS:
            return False, "NOT_ALLOWED: The app places the order itself after the user says yes."
        if name == "add_to_cart":
            if refusal := self._refuse_dish(str(args.get("dish_id", "")).strip().upper()):
                return False, refusal
            if not self.may_replace_cart:
                args = args | {"replace_cart": False}
        if name == "preview_order" and self.stated_limit is not None:
            args = args | {"max_total": self.stated_limit}

        ok, result = await self.call(name, args)
        if ok:
            self._remember_dishes(result)
        elif "DIFFERENT_RESTAURANT" in result:
            self.memory.may_replace_cart = True
            result = "DIFFERENT_RESTAURANT: Ask the user whether to empty the cart first. Do not add it now."
        return ok, result

    def _refuse_dish(self, dish_id: str) -> str | None:
        seen = self.memory.seen.get(dish_id)
        if seen is None:
            return "UNKNOWN_DISH: This id did not come from a search or menu. Search first."
        dish = SimpleNamespace(name=seen[0], allergens=seen[1])
        if hit := [a for a in self.memory.avoid if guardrails.contains_allergen(dish, a)]:
            return f"ALLERGEN_CONFLICT: {dish.name} contains {', '.join(hit)}, which the user said to avoid."
        return None

    def _remember_dishes(self, result: dict) -> None:
        groups = [result.get("dishes") or []]
        groups += [r["matching_dishes"] for r in result.get("restaurants") or []]
        for dish in (d for group in groups for d in group):
            self.memory.seen[dish["dish_id"]] = [dish["name"], dish["allergens"]]


@asynccontextmanager
async def open_toolbox(user: User, memory: Memory, message: str) -> AsyncIterator[ToolBox]:
    """Connect to our own MCP server like any other client, with a token that lasts five minutes."""
    settings = get_settings()
    url = settings.mcp_internal_url or f"{settings.public_base_url.rstrip('/')}/mcp"
    token = accounts.issue_token(user, "twiggy-mcp", timedelta(minutes=5))
    async with (
        httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}, timeout=30) as http,
        streamable_http_client(url, http_client=http) as streams,
        ClientSession(streams[0], streams[1]) as session,
    ):
        await session.initialize()
        yield ToolBox(session, memory, message)


def for_model(name: str, result: dict | str) -> str:
    """Drop what the model does not need, and always hide the confirmation id."""
    if isinstance(result, str):
        return result
    slim = {k: v for k, v in result.items() if k not in ("confirmation_id", "expires_at", "next_step")}
    drop = ("summary", "price_band", "open_hours", "is_open", "city", "jain_friendly", "prep_minutes")
    for restaurant in slim.get("restaurants") or []:
        restaurant["matching_dishes"] = [
            {k: v for k, v in d.items() if k not in drop} for d in restaurant["matching_dishes"]
        ]
    if "restaurants" in slim:
        slim["restaurants"] = [{k: v for k, v in r.items() if k not in drop} for r in slim["restaurants"]]
    if "dishes" in slim:
        slim["dishes"] = [{k: v for k, v in d.items() if k not in drop} for d in slim["dishes"]]
    return json.dumps(slim, ensure_ascii=False)


def label(name: str, args: dict, memory: Memory) -> str:
    """What the user sees while a tool runs."""
    dish = memory.seen.get(str(args.get("dish_id", "")).upper(), ["the dish"])[0]
    match name:
        case "search_restaurants":
            what = args.get("query") or args.get("cuisine") or "dishes that fit"
            return f"Looking for {what}"
        case "get_menu":
            return "Reading the menu"
        case "add_to_cart":
            return f"Adding {dish}"
        case "update_cart_item":
            return f"Removing {dish}" if args.get("quantity") == 0 else f"Changing {dish}"
        case "view_cart":
            return "Checking your cart"
        case "preview_order":
            return "Preparing your bill"
        case "place_order":
            return "Placing your order"
        case "track_order":
            return "Finding your order"
        case "cancel_order":
            return "Cancelling your order"
    return "Working on it"


# Error messages are written for the model ("ask the user..."), so people see these instead.
_PROBLEMS = {
    "ALLERGEN_CONFLICT": "Not added: it contains something you avoid",
    "DIET_CONFLICT": "Not added: it does not fit your diet",
    "RESTAURANT_CLOSED": "This restaurant is closed right now",
    "DIFFERENT_RESTAURANT": "Your cart has food from another restaurant",
    "OUT_OF_DELIVERY_AREA": "This restaurant does not deliver to you",
    "OVER_REQUEST_LIMIT": "Over the limit you set, so looking again",
    "UNKNOWN_DISH": "Checking the menu first",
    "CART_EMPTY": "Your cart is empty",
    "CART_CHANGED": "Your cart changed, so here is a new bill",
    "CONFIRMATION_EXPIRED": "That bill expired, so here is a new one",
    "CANNOT_CANCEL": "Too late to cancel: the kitchen has started",
    "ORDER_NOT_FOUND": "No order found",
}


def summary(name: str, ok: bool, result: dict | str) -> str:
    if not ok:
        return _PROBLEMS.get(str(result).partition(":")[0], "That did not work, trying another way")
    match name:
        case "search_restaurants":
            count = result["total_restaurants"]
            return f"Found {count} restaurant{'s' if count != 1 else ''}"
        case "get_menu":
            return f"{len(result['dishes'])} dishes you can eat"
        case "add_to_cart" | "update_cart_item" | "view_cart":
            return f"Cart total ₹{result['total']}"
        case "preview_order":
            return f"Total ₹{result['cart']['total']}, about {result['eta_minutes']} minutes"
        case "track_order" | "cancel_order":
            return result["status"].replace("_", " ").capitalize()
    return "Done"

"""Genie's line to the Twiggy MCP server. It connects like any other client, so it gets no shortcuts."""

import itertools
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import timedelta

import httpx2
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client

from app.config import get_settings
from app.db.models import User
from app.domain import accounts
from app.domain.errors import FOR_PEOPLE

Emit = Callable[[tuple[str, dict]], None]
_ids = itertools.count(1)
_TLS = httpx2.create_ssl_context()  # loading certificates takes 14 ms, so do it once


class ToolError(Exception):
    """The server refused. `code` is stable; the text explains it to a model."""

    def __init__(self, message: str):
        super().__init__(message)
        self.code = message.partition(":")[0]

    @property
    def for_people(self) -> str:
        return FOR_PEOPLE.get(self.code, "That did not work")


class ToolBox:
    def __init__(self, session: ClientSession):
        self.session = session
        self.calls = 0

    async def quiet(self, tool: str, **args) -> dict:
        result = await self.session.call_tool(tool, {k: v for k, v in args.items() if v is not None})
        if result.is_error:
            raise ToolError(result.content[0].text.removeprefix(f"Error executing tool {tool}: "))
        return result.structured_content

    async def call(self, emit: Emit, label: str, tool: str, **args) -> dict:
        """Call a tool and show the step to the user as it happens."""
        call_id = f"step_{next(_ids)}"
        self.calls += 1
        emit(("tool_start", {"id": call_id, "tool": tool, "label": label}))
        try:
            result = await self.quiet(tool, **args)
        except ToolError as error:
            emit(("tool_end", {"id": call_id, "ok": False, "summary": error.for_people}))
            raise
        ok = result.get("result") != "second_confirmation_required"
        emit(("tool_end", {"id": call_id, "ok": ok, "summary": _summary(tool, result)}))
        return result


def _summary(tool: str, result: dict) -> str:
    match tool:
        case "search_restaurants":
            count = result["total_restaurants"]
            return f"Found {count} restaurant{'s' if count != 1 else ''}"
        case "get_menu":
            return f"{len(result['dishes'])} dishes you can eat"
        case "add_to_cart" | "update_cart_item" | "view_cart":
            return f"Cart total ₹{result['total']}"
        case "preview_order" | "preview_group_order":
            return f"Total ₹{result['cart']['total']}, about {result['eta_minutes']} minutes"
        case "place_order":
            return "Order placed" if result["result"] == "order_placed" else "This one needs a second yes"
        case "open_group_order":
            people = sum(bool(p["items"]) for p in result["people"])
            if not people:
                return "Link ready to share"
            return f"{people} {'person has' if people == 1 else 'people have'} added dishes"
        case "track_order" | "cancel_order":
            return result["status"].replace("_", " ").capitalize()
    return "Done"


@asynccontextmanager
async def open_toolbox(user: User) -> AsyncIterator[ToolBox]:
    """Connect to our own /mcp with a token that lasts five minutes."""
    url = get_settings().mcp_internal_url or get_settings().mcp_url
    token = accounts.issue_token(user, "twiggy-mcp", timedelta(minutes=5))
    async with (
        httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}, timeout=30, verify=_TLS) as http,
        streamable_http_client(url, http_client=http) as streams,
        # Our own server checked its answer already. Checking again would download every schema each time.
        ClientSession(streams[0], streams[1], validate_tool_results=False) as session,
    ):
        await session.initialize()
        yield ToolBox(session)

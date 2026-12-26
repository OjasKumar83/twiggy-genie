import asyncio
from datetime import timedelta

import httpx2
import pytest
from sqlalchemy import update

from app.db.models import Confirmation, Order, utcnow
from app.db.session import session_scope
from tests.conftest import BASE, connect, make_token

pytestmark = pytest.mark.anyio
TOOLS = {
    "search_restaurants", "get_menu", "add_to_cart", "view_cart",
    "preview_order", "place_order", "track_order", "cancel_order",
}  # fmt: skip


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def test_contract_tools_have_schemas():
    async with connect(make_token()) as c:
        tools = {t.name: t for t in (await c.session.list_tools()).tools}
        assert TOOLS <= tools.keys()
        assert all(t.input_schema and t.output_schema for t in tools.values())


async def test_mcp_rejects_missing_and_bad_tokens():
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    for headers in ({}, {"Authorization": "Bearer nope"}):
        assert httpx2.post(f"{BASE}/mcp", json=body, headers=headers).status_code == 401


async def test_happy_path_then_id_cannot_be_reused():
    async with connect(make_token()) as c:
        await c.ok("add_to_cart", dish_id="D0001")
        preview = await c.ok("preview_order")
        placed = await c.ok("place_order", confirmation_id=preview["confirmation_id"])
        assert placed["result"] == "order_placed" and placed["order"]["total"] == 343
        assert (await c.ok("view_cart"))["items"] == []
        await c.fails("place_order", "CONFIRMATION_USED", confirmation_id=preview["confirmation_id"])
        assert (await c.ok("track_order"))["status"] == "PLACED"
        cancelled = await c.ok("cancel_order", order_id=placed["order"]["order_id"])
        assert cancelled["status"] == "CANCELLED"


async def test_made_up_and_expired_ids_fail():
    async with connect(make_token()) as c:
        await c.ok("add_to_cart", dish_id="D0001")
        await c.fails("place_order", "CONFIRMATION_INVALID", confirmation_id="cnf_guess")
        cid = (await c.ok("preview_order"))["confirmation_id"]
        with session_scope() as db:
            db.execute(update(Confirmation).where(Confirmation.id == cid).values(expires_at=utcnow()))
        await c.fails("place_order", "CONFIRMATION_EXPIRED", confirmation_id=cid)


async def test_changing_the_cart_invalidates_the_id():
    async with connect(make_token()) as c:
        await c.ok("add_to_cart", dish_id="D0001")
        cid = (await c.ok("preview_order"))["confirmation_id"]
        await c.ok("update_cart_item", dish_id="D0001", quantity=2)
        await c.fails("place_order", "CART_CHANGED", confirmation_id=cid)


async def test_over_budget_is_warned_about_but_needs_one_yes():
    async with connect(make_token(budget=300)) as c:
        await c.ok("add_to_cart", dish_id="D0001")
        bill = await c.ok("preview_order")
        assert "above your usual budget of ₹300" in bill["warnings"][0]
        placed = await c.ok("place_order", confirmation_id=bill["confirmation_id"])
        assert placed["result"] == "order_placed"


async def test_a_bill_from_before_an_order_cannot_order_again():
    async with connect(make_token()) as c:
        await c.ok("add_to_cart", dish_id="D0001")
        old = (await c.ok("preview_order"))["confirmation_id"]
        new = (await c.ok("preview_order"))["confirmation_id"]
        await c.ok("place_order", confirmation_id=new)
        await c.ok("add_to_cart", dish_id="D0001")  # the same cart again
        await c.fails("place_order", "CONFIRMATION_USED", confirmation_id=old)


@pytest.mark.parametrize(("budget", "quantity"), [(None, 6), (300, 6)])
async def test_large_orders_ask_twice(budget, quantity):
    async with connect(make_token(budget=budget)) as c:
        await c.ok("add_to_cart", dish_id="D0001", quantity=quantity)
        preview = await c.ok("preview_order")
        assert preview["warnings"]
        first = await c.ok("place_order", confirmation_id=preview["confirmation_id"])
        assert first["result"] == "second_confirmation_required" and first["order"] is None
        await c.fails("track_order", "ORDER_NOT_FOUND")
        second = await c.ok("place_order", confirmation_id=first["confirmation_id"])
        assert second["result"] == "order_placed"


async def test_stated_limit_is_enforced():
    async with connect(make_token()) as c:
        await c.ok("add_to_cart", dish_id="D0001")
        await c.fails("preview_order", "OVER_REQUEST_LIMIT", max_total=300)


async def test_users_cannot_touch_each_other():
    async with connect(make_token()) as a, connect(make_token()) as b:
        await a.ok("add_to_cart", dish_id="D0001")
        cid = (await a.ok("preview_order"))["confirmation_id"]
        assert (await b.ok("view_cart"))["items"] == []
        await b.ok("add_to_cart", dish_id="D0001")
        await b.fails("place_order", "CONFIRMATION_INVALID", confirmation_id=cid)
        order_id = (await a.ok("place_order", confirmation_id=cid))["order"]["order_id"]
        await b.fails("track_order", "ORDER_NOT_FOUND", order_id=order_id)
        await b.fails("cancel_order", "ORDER_NOT_FOUND", order_id=order_id)


async def test_racing_requests_place_one_order():
    async with connect(make_token()) as c:
        await c.ok("add_to_cart", dish_id="D0001")
        cid = (await c.ok("preview_order"))["confirmation_id"]
        calls = [c.session.call_tool("place_order", {"confirmation_id": cid}) for _ in range(5)]
        results = await asyncio.gather(*calls)
        assert sum(not r.is_error for r in results) == 1


async def test_lifecycle_and_late_cancel():
    async with connect(make_token()) as c:
        await c.ok("add_to_cart", dish_id="D0001")
        cid = (await c.ok("preview_order"))["confirmation_id"]
        oid = (await c.ok("place_order", confirmation_id=cid))["order"]["order_id"]
        for age, status in [
            (31, "ACCEPTED"),
            (91, "PREPARING"),
            (151, "OUT_FOR_DELIVERY"),
            (241, "DELIVERED"),
        ]:
            with session_scope() as db:
                placed_at = utcnow() - timedelta(seconds=age)
                db.execute(update(Order).where(Order.id == oid).values(placed_at=placed_at))
            assert (await c.ok("track_order", order_id=oid))["status"] == status
        await c.fails("cancel_order", "CANNOT_CANCEL", order_id=oid)


async def test_other_city_and_mixed_restaurants_are_refused():
    async with connect(make_token(city="Mumbai")) as c:
        await c.ok("add_to_cart", dish_id="D0001")
        await c.fails("preview_order", "OUT_OF_DELIVERY_AREA")
        await c.fails("add_to_cart", "DIFFERENT_RESTAURANT", dish_id="D0027")
        swapped = await c.ok("add_to_cart", dish_id="D0027", replace_cart=True)
        assert [i["dish_id"] for i in swapped["items"]] == ["D0027"]


async def test_simultaneous_first_calls_share_one_cart():
    for _ in range(5):
        async with connect(make_token()) as c:
            results = await asyncio.gather(*(c.session.call_tool("view_cart", {}) for _ in range(6)))
            assert [r.content for r in results if r.is_error] == []


async def test_simultaneous_adds_are_all_counted():
    async with connect(make_token()) as c:
        await c.ok("view_cart")
        await asyncio.gather(*(c.ok("add_to_cart", dish_id="D0001") for _ in range(5)))
        assert (await c.ok("view_cart"))["items"][0]["quantity"] == 5


async def test_cancel_needs_an_order_id():
    async with connect(make_token()) as c:
        await c.ok("add_to_cart", dish_id="D0001")
        cid = (await c.ok("preview_order"))["confirmation_id"]
        await c.ok("place_order", confirmation_id=cid)
        await c.fails("cancel_order", "ORDER_NOT_FOUND", order_id="")
        assert (await c.ok("track_order"))["status"] == "PLACED"

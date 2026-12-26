import json
from collections import Counter
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import timedelta
from uuid import uuid4

import fastapi.routing
import httpx2
import pytest
from sqlalchemy import select, update

from app.api import deps
from app.config import get_settings
from app.db.models import Order, Restaurant, User, utcnow
from app.db.session import session_scope
from tests.conftest import BASE, connect, make_token

PASSWORD = "correct-horse-battery"
DOSA = "D0001"  # ₹343, veg, no allergens
CHICKEN = "D0002"  # nonveg
UPMA = "D0003"  # veg, contains tree_nut
MCP_BODY = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}

NewUser = Callable[..., httpx2.Client]


@pytest.fixture
def anyio_backend():
    return "asyncio"


def new_client() -> httpx2.Client:
    return httpx2.Client(base_url=BASE, timeout=10)


def account(**overrides) -> dict:
    return {
        "name": "Asha",
        "email": f"{uuid4().hex}@example.com",
        "password": PASSWORD,
        "diet": "nonveg",
        "allergens": [],
        "city": "Bengaluru",
    } | overrides


@pytest.fixture
def new_user() -> Iterator[NewUser]:
    """Sign up a fresh user and return a client holding their session cookie."""
    clients: list[httpx2.Client] = []

    def make(**overrides) -> httpx2.Client:
        client = new_client()
        clients.append(client)
        response = client.post("/api/auth/signup", json=account(**overrides))
        assert response.status_code == 201, response.text
        return client

    yield make
    for client in clients:
        client.close()


def assert_error(response: httpx2.Response, status: int, code: str) -> None:
    assert (response.status_code, response.json().get("code")) == (status, code), response.text


def add(client: httpx2.Client, dish_id: str = DOSA, quantity: int = 1) -> httpx2.Response:
    return client.post("/api/cart/items", json={"dish_id": dish_id, "quantity": quantity})


def preview(client: httpx2.Client) -> str:
    response = client.post("/api/cart/preview")
    assert response.status_code == 200, response.text
    return response.json()["confirmation_id"]


def place(client: httpx2.Client, confirmation_id: str) -> httpx2.Response:
    return client.post("/api/orders", json={"confirmation_id": confirmation_id})


def order_dosa(client: httpx2.Client) -> str:
    assert add(client).status_code == 200
    response = place(client, preview(client))
    assert response.status_code == 200, response.text
    return response.json()["order"]["order_id"]


def age_order(order_id: str, seconds: float) -> None:
    with session_scope() as db:
        placed_at = utcnow() - timedelta(seconds=seconds)
        db.execute(update(Order).where(Order.id == order_id).values(placed_at=placed_at))


def next_event(lines: Iterator[str]) -> dict:
    for line in lines:
        if line.startswith("data: "):
            return json.loads(line.removeprefix("data: "))
    raise AssertionError("the stream ended without another event")


def test_signup_login_logout_and_me(new_user):
    email = f"{uuid4().hex}@example.com"
    with new_client() as client:
        signed_up = client.post("/api/auth/signup", json=account(email=email.upper(), budget=500))
        assert signed_up.status_code == 201, signed_up.text
        profile = signed_up.json()
        assert profile["email"] == email and profile["budget"] == 500
        assert profile["address"] == "City Centre, Bengaluru"
        assert "password" not in signed_up.text

        cookie = signed_up.headers["set-cookie"].lower()
        for flag in ("twiggy_session=", "httponly", "samesite=lax", "path=/", "max-age=604800"):
            assert flag in cookie
        assert "secure" not in cookie
        token = client.cookies["twiggy_session"]
        assert client.get("/api/auth/me").json() == profile
        bearer = {"Authorization": f"Bearer {token}"}
        assert httpx2.get(f"{BASE}/api/auth/me", headers=bearer).json() == profile

        assert client.post("/api/auth/logout").status_code == 204
        assert_error(client.get("/api/auth/me"), 401, "UNAUTHENTICATED")

        logged_in = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
        assert logged_in.status_code == 200 and logged_in.json() == profile
        assert client.get("/api/auth/me").status_code == 200


def test_https_deployment_sets_a_secure_cookie(monkeypatch):
    monkeypatch.setattr(get_settings(), "public_base_url", "https://twiggy.example")
    response = httpx2.post(f"{BASE}/api/auth/signup", json=account())
    assert "secure" in response.headers["set-cookie"].lower()


def test_wrong_password_and_unknown_email_look_the_same():
    body = account()
    assert httpx2.post(f"{BASE}/api/auth/signup", json=body).status_code == 201
    url = f"{BASE}/api/auth/login"
    wrong = httpx2.post(url, json={"email": body["email"], "password": "not-the-password"})
    unknown = httpx2.post(url, json={"email": "nobody@example.com", "password": PASSWORD})
    assert_error(wrong, 401, "INVALID_LOGIN")
    assert (wrong.status_code, wrong.json()) == (unknown.status_code, unknown.json())
    assert "set-cookie" not in wrong.headers


def test_duplicate_email_and_bad_input_are_refused():
    url = f"{BASE}/api/auth/signup"
    body = account()
    assert httpx2.post(url, json=body).status_code == 201
    assert_error(httpx2.post(url, json=body | {"email": body["email"].upper()}), 409, "EMAIL_TAKEN")
    for bad in (
        {"email": "not-an-email"},
        {"email": "a b@example.com"},
        {"password": "short"},
        {"password": "x" * 129},
        {"name": "  "},
        {"budget": -1},
    ):
        assert httpx2.post(url, json=account(**bad)).status_code == 422, bad
    assert_error(httpx2.post(url, json=account(city="Atlantis")), 400, "INVALID_CITY")
    assert_error(httpx2.post(url, json=account(diet="carnivore")), 400, "INVALID_DIET")


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/auth/me"),
        ("PATCH", "/api/auth/me"),
        ("POST", "/api/auth/mcp-token"),
        ("GET", "/api/restaurants"),
        ("GET", "/api/restaurants/R001/menu"),
        ("GET", "/api/cart"),
        ("POST", "/api/cart/items"),
        ("PATCH", "/api/cart/items/D0001"),
        ("POST", "/api/cart/preview"),
        ("POST", "/api/orders"),
        ("GET", "/api/orders"),
        ("GET", "/api/orders/x"),
        ("POST", "/api/orders/x/cancel"),
        ("GET", "/api/orders/x/events"),
    ],
)
def test_routes_require_sign_in(method, path):
    body = {"dish_id": DOSA, "quantity": 1, "confirmation_id": "x"} if method != "GET" else None
    response = httpx2.request(method, f"{BASE}{path}", json=body)
    assert_error(response, 401, "UNAUTHENTICATED")


@pytest.mark.anyio
async def test_web_and_mcp_tokens_are_not_interchangeable(new_user):
    client = new_user()
    web_token = client.cookies["twiggy_session"]
    issued = client.post("/api/auth/mcp-token").json()
    assert issued["mcp_url"] == f"{BASE}/mcp"

    for mcp_token in (issued["token"], make_token()):
        for headers in ({"Authorization": f"Bearer {mcp_token}"}, {"Cookie": f"twiggy_session={mcp_token}"}):
            assert_error(httpx2.get(f"{BASE}/api/auth/me", headers=headers), 401, "UNAUTHENTICATED")

    bearer = {"Authorization": f"Bearer {web_token}"}
    assert httpx2.post(f"{BASE}/mcp", json=MCP_BODY, headers=bearer).status_code == 401

    # The issued token is for the same user: what MCP adds, the website sees.
    async with connect(issued["token"]) as mcp:
        await mcp.ok("add_to_cart", dish_id=DOSA)
    assert client.get("/api/cart").json()["total"] == 343


def pin(email: str) -> tuple[float, float]:
    with session_scope() as db:
        user = db.scalar(select(User).where(User.email == email))
        return user.lat, user.lng


def test_profile_updates_and_city_change(new_user):
    client = new_user(address="12 MG Road", budget=500)
    before = client.get("/api/auth/me").json()
    start = pin(before["email"])

    patched = client.patch("/api/auth/me", json={"name": "Ravi", "allergens": ["Peanuts"]}).json()
    assert patched == before | {"name": "Ravi", "allergens": ["peanut"]}
    # Sending the current city again keeps the address.
    assert client.patch("/api/auth/me", json={"city": "bangalore"}).json()["address"] == "12 MG Road"

    moved = client.patch("/api/auth/me", json={"city": "Mumbai"}).json()
    assert (moved["city"], moved["address"]) == ("Mumbai", "City Centre, Mumbai")
    assert pin(before["email"]) != start

    back = client.patch("/api/auth/me", json={"city": "Bengaluru", "address": "9 MG Road"}).json()
    assert back["address"] == "9 MG Road" and pin(before["email"]) == start

    assert client.patch("/api/auth/me", json={"budget": None}).json()["budget"] is None
    # A refused update changes nothing, not even the valid fields sent with it.
    assert_error(client.patch("/api/auth/me", json={"name": "Zed", "diet": "carnivore"}), 400, "INVALID_DIET")
    assert client.get("/api/auth/me").json()["name"] == "Ravi"


def test_a_failed_commit_is_not_reported_as_success(new_user, monkeypatch):
    client = new_user()

    @contextmanager
    def failing_scope():
        with session_scope() as db:
            yield db
            raise RuntimeError("simulated commit failure")

    with monkeypatch.context() as patch:
        patch.setattr(deps, "session_scope", failing_scope)
        assert add(client).status_code == 500
    # The server closes the connection after a crash, so look again on a new one.
    with httpx2.Client(base_url=BASE, cookies=client.cookies) as fresh:
        assert fresh.get("/api/cart").json()["items"] == []


def test_a_burst_of_requests_does_not_exhaust_the_database_pool(new_user):
    client = new_user()
    with ThreadPoolExecutor(100) as pool:
        statuses = Counter(pool.map(lambda _: client.get("/api/auth/me").status_code, range(100)))
    assert statuses == {200: 100}


def test_catalog_never_leaks_raw_descriptions(new_user):
    client = new_user()
    with session_scope() as db:
        rows = db.execute(select(Restaurant.id, Restaurant.city, Restaurant.raw_description)).all()
    found = client.get("/api/restaurants", params={"limit": 100, "include_closed": True})
    assert found.status_code == 200
    local = [r for r in rows if r.city == "Bengaluru"]
    assert found.json()["total_restaurants"] == len(local)
    pages = [found.text] + [client.get(f"/api/restaurants/{r.id}/menu").text for r in local]
    for page in pages:
        assert "raw_description" not in page
        assert not any(r.raw_description in page for r in rows)

    filtered = client.get("/api/restaurants", params={"veg_only": True, "max_price": 250}).json()
    dishes = [d for r in filtered["restaurants"] for d in r["matching_dishes"]]
    assert dishes and all(d["veg_type"] == "veg" and d["price"] <= 250 for d in dishes)
    assert client.get("/api/restaurants", params={"min_spice": 9}).status_code == 422
    assert_error(client.get("/api/restaurants/R999/menu"), 404, "RESTAURANT_NOT_FOUND")


def test_cart_preview_order_flow(new_user):
    client = new_user()
    assert client.get("/api/cart").json()["items"] == []
    assert_error(client.post("/api/cart/preview"), 400, "CART_EMPTY")
    assert_error(add(client, "D9999"), 404, "DISH_NOT_FOUND")
    assert_error(add(client, quantity=0), 400, "INVALID_QUANTITY")

    assert add(client).json()["total"] == 343
    assert add(client, "D0027").json()["code"] == "DIFFERENT_RESTAURANT"
    assert client.patch(f"/api/cart/items/{DOSA}", json={"quantity": 2}).json()["total"] == 686
    assert client.patch(f"/api/cart/items/{DOSA}", json={"quantity": 0}).json()["items"] == []
    assert_error(client.patch(f"/api/cart/items/{DOSA}", json={"quantity": 1}), 400, "NOT_IN_CART")

    add(client)
    assert_error(client.post("/api/cart/preview", json={"max_total": 300}), 400, "OVER_REQUEST_LIMIT")
    cid = preview(client)
    assert_error(place(client, "cnf_guess"), 400, "CONFIRMATION_INVALID")
    placed = place(client, cid).json()
    assert placed["result"] == "order_placed" and placed["order"]["total"] == 343
    assert_error(place(client, cid), 409, "CONFIRMATION_USED")
    assert client.get("/api/cart").json()["items"] == []

    order_id = placed["order"]["order_id"]
    assert client.get(f"/api/orders/{order_id}").json()["status"] == "PLACED"
    newer = order_dosa(client)
    assert [o["order_id"] for o in client.get("/api/orders").json()] == [newer, order_id]

    assert client.post(f"/api/orders/{order_id}/cancel").json()["status"] == "CANCELLED"
    assert_error(client.post(f"/api/orders/{order_id}/cancel"), 409, "CANNOT_CANCEL")
    assert_error(client.get("/api/orders/nope"), 404, "ORDER_NOT_FOUND")


def test_order_history_is_limited_to_twenty(new_user):
    client = new_user()
    ids = [order_dosa(client) for _ in range(21)]
    assert [o["order_id"] for o in client.get("/api/orders").json()] == ids[:0:-1]


def test_large_order_needs_a_second_confirmation(new_user):
    client = new_user()
    add(client, quantity=6)  # ₹2,058
    first = place(client, preview(client)).json()
    assert first["result"] == "second_confirmation_required" and first["order"] is None
    assert client.get("/api/orders").json() == []
    second = place(client, first["confirmation_id"]).json()
    assert second["result"] == "order_placed" and second["order"]["total"] == 2058


def test_diet_and_allergen_refusals(new_user):
    client = new_user(diet="veg", allergens=["tree_nut"])
    assert_error(add(client, CHICKEN), 409, "DIET_CONFLICT")
    assert_error(add(client, UPMA), 409, "ALLERGEN_CONFLICT")
    assert client.get("/api/cart").json()["items"] == []
    shown = {d["dish_id"] for d in client.get("/api/restaurants/R001/menu").json()["dishes"]}
    assert DOSA in shown and not shown & {CHICKEN, UPMA}


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"diet": "veg"}, "DIET_CONFLICT"),
        ({"address": "99 Somewhere Else"}, "CART_CHANGED"),
        ({"city": "Mumbai"}, "OUT_OF_DELIVERY_AREA"),
    ],
)
def test_profile_change_after_preview_blocks_the_order(new_user, change, code):
    client = new_user()
    add(client, CHICKEN)
    cid = preview(client)
    assert client.patch("/api/auth/me", json=change).status_code == 200
    response = place(client, cid)
    assert response.json()["code"] == code, response.text
    assert client.get("/api/orders").json() == []


def test_users_cannot_touch_each_others_orders(new_user):
    alice, bob = new_user(), new_user()
    order_id = order_dosa(alice)
    assert_error(bob.get(f"/api/orders/{order_id}"), 404, "ORDER_NOT_FOUND")
    assert_error(bob.post(f"/api/orders/{order_id}/cancel"), 404, "ORDER_NOT_FOUND")
    with bob.stream("GET", f"/api/orders/{order_id}/events") as response:
        assert response.status_code == 404
        response.read()
        assert_error(response, 404, "ORDER_NOT_FOUND")
    assert bob.get("/api/orders").json() == []
    assert alice.get(f"/api/orders/{order_id}").json()["status"] == "PLACED"

    add(alice)
    cid = preview(alice)
    add(bob)
    assert_error(place(bob, cid), 400, "CONFIRMATION_INVALID")


def test_events_send_at_once_then_on_change_and_end(new_user, monkeypatch):
    monkeypatch.setattr(fastapi.routing, "_PING_INTERVAL", 0.2)
    client = new_user()
    order_id = order_dosa(client)
    with client.stream("GET", f"/api/orders/{order_id}/events") as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        lines = response.iter_lines()
        first = next_event(lines)
        assert (first["order_id"], first["status"]) == (order_id, "PLACED")
        assert any(line.startswith(":") for line in lines if line)  # heartbeat while nothing changes

        # Other requests are served while the stream is open.
        assert client.post(f"/api/orders/{order_id}/cancel").status_code == 200
        assert next_event(lines)["status"] == "CANCELLED"
        assert not [line for line in lines if line.startswith("data:")]  # the server closed it


def test_open_streams_hold_no_database_connection(new_user):
    client = new_user()
    order_id = order_dosa(client)
    streams = [client.stream("GET", f"/api/orders/{order_id}/events") for _ in range(20)]
    try:
        for stream in streams:
            assert next_event(stream.__enter__().iter_lines())["status"] == "PLACED"
        assert client.get("/api/auth/me").status_code == 200
    finally:
        client.post(f"/api/orders/{order_id}/cancel")
        for stream in streams:
            stream.__exit__(None, None, None)


def test_events_follow_the_order_to_delivery(new_user):
    client = new_user()
    order_id = order_dosa(client)
    age_order(order_id, 239)
    with client.stream("GET", f"/api/orders/{order_id}/events") as response:
        events = [json.loads(line[6:]) for line in response.iter_lines() if line.startswith("data: ")]
    assert [e["status"] for e in events] == ["OUT_FOR_DELIVERY", "DELIVERED"]

    with client.stream("GET", f"/api/orders/{order_id}/events") as response:
        again = [line for line in response.iter_lines() if line.startswith("data: ")]
    assert len(again) == 1  # already delivered: one event, then the end


def test_delivery_time_follows_the_address(new_user):
    def minutes(client):
        return client.get("/api/restaurants/R001/menu").json()["dishes"][0]["eta_minutes"]

    near = new_user(address="Flat 2, Koramangala 5th Block, Bengaluru")
    far = new_user(address="Tower 3, Whitefield")
    assert minutes(far) > minutes(near)
    before = minutes(far)
    far.patch("/api/auth/me", json={"address": "14, J.P. Nagar 2nd Phase"}).raise_for_status()
    assert minutes(far) < before
    far.patch("/api/auth/me", json={"city": "Pune", "address": "Baner Road"}).raise_for_status()
    assert "Baner" in near.get("/api/auth/areas").json()["Pune"]


def test_password_guessing_is_stopped_without_locking_out_others(new_user):
    email = new_user().get("/api/auth/me").json()["email"]
    with new_client() as client:
        wrong = [client.post("/api/auth/login", json={"email": email, "password": "nope"}) for _ in range(9)]
        assert [r.status_code for r in wrong] == [401] * 8 + [429]
        right = {"email": email, "password": PASSWORD}
        assert client.post("/api/auth/login", json=right).status_code == 429  # even the right one must wait
    other = new_user().get("/api/auth/me").json()["email"]
    with new_client() as client:
        assert client.post("/api/auth/login", json={"email": other, "password": PASSWORD}).status_code == 200

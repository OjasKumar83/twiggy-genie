"""Offers change what people pay, so they must be exact and must not weaken any confirmation rule."""

from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import httpx2
import pytest

from app.domain.offers import OFFERS, for_restaurant
from tests.conftest import BASE

DOSA = "D0001"  # ₹343 at R001: ₹75 off above ₹399


def user(**overrides) -> httpx2.Client:
    client = httpx2.Client(base_url=BASE, timeout=10)
    profile = {"diet": "nonveg", "allergens": [], "city": "Bengaluru", "budget": None} | overrides
    body = {"name": "Asha", "email": f"{uuid4().hex}@example.com", "password": "long-enough-1"} | profile
    client.post("/api/auth/signup", json=body).raise_for_status()
    return client


def add(client: httpx2.Client, quantity: int, dish: str = DOSA) -> dict:
    return client.post("/api/cart/items", json={"dish_id": dish, "quantity": quantity}).json()


@pytest.mark.parametrize(
    ("offer", "subtotal", "saving"),
    [
        (0, 198, 0),
        (0, 199, 39),
        (0, 5000, 100),
        (1, 398, 0),
        (1, 399, 75),
        (2, 0, 0),
        (2, 95, 9),
        (2, 9999, 150),
    ],
)
def test_saving_is_exact(offer, subtotal, saving):
    assert OFFERS[offer].saving(subtotal) == saving


def test_offer_applies_only_after_a_tap_and_reaches_the_order():
    me = user()
    assert me.get("/api/cart/offer").json() is None
    add(me, 1)
    assert me.get("/api/cart/offer").json()["add_more"] == 399 - 343
    assert me.post("/api/cart/offer").json()["code"] == "OFFER_MINIMUM"
    assert add(me, 1)["total"] == 686  # nothing comes off until the user taps
    cart = me.post("/api/cart/offer").json()
    assert (cart["subtotal"], cart["discount"], cart["total"]) == (686, 75, 611)
    bill = me.post("/api/cart/preview").json()
    order = me.post("/api/orders", json={"confirmation_id": bill["confirmation_id"]}).json()["order"]
    assert (bill["cart"]["total"], order["total"], order["discount"]) == (611, 611, 75)
    assert add(me, 2)["discount"] == 0  # the next cart starts without it


@pytest.mark.parametrize("change", ["post", "delete"])
def test_changing_the_offer_voids_the_confirmation(change):
    me = user()
    add(me, 2)
    if change == "delete":
        me.post("/api/cart/offer")
    old = me.post("/api/cart/preview").json()["confirmation_id"]
    me.request(change, "/api/cart/offer").raise_for_status()
    assert me.post("/api/orders", json={"confirmation_id": old}).json()["code"] == "CART_CHANGED"


def test_offer_cannot_hide_an_order_above_2000():
    me = user()
    add(me, 6)  # ₹2,058, and ₹1,983 after the offer
    assert me.post("/api/cart/offer").json()["total"] == 1983
    bill = me.post("/api/cart/preview").json()
    first = me.post("/api/orders", json={"confirmation_id": bill["confirmation_id"]}).json()
    assert first["result"] == "second_confirmation_required"
    assert "₹2058 before the offer" in first["reasons"][0]
    second = me.post("/api/orders", json={"confirmation_id": first["confirmation_id"]}).json()
    assert second["order"]["total"] == 1983


def test_offer_waits_below_its_minimum_and_never_moves_restaurant():
    me = user()
    add(me, 2)
    me.post("/api/cart/offer")
    fewer = me.patch(f"/api/cart/items/{DOSA}", json={"quantity": 1}).json()
    assert (fewer["discount"], fewer["total"]) == (0, 343)
    assert add(me, 1)["discount"] == 75
    found = me.get("/api/restaurants").json()["restaurants"]  # open restaurants only
    menu = next(r["restaurant_id"] for r in found if r["restaurant_id"] != "R001")
    dish = me.get(f"/api/restaurants/{menu}/menu").json()["dishes"][0]["dish_id"]
    moved = me.post("/api/cart/items", json={"dish_id": dish, "quantity": 9, "replace_cart": True}).json()
    assert moved["restaurant_id"] == menu and moved["discount"] == 0


def test_offers_list_matches_what_the_cart_applies():
    offers = user().get("/api/offers").json()
    assert offers and all(o["title"] == for_restaurant(o["restaurant_id"]).title for o in offers)


@pytest.mark.parametrize("city", ["Bengaluru", "Chennai", "Delhi", "Hyderabad", "Mumbai", "Pune"])
def test_every_city_has_every_offer(city):
    assert {o["title"] for o in user(city=city).get("/api/offers").json()} == {o.title for o in OFFERS}


def test_saving_dishes_is_private_repeatable_and_safe():
    me, other = user(), user()
    with ThreadPoolExecutor(5) as pool:  # five quick taps
        codes = list(pool.map(lambda _: me.put(f"/api/saved/{DOSA}").status_code, range(5)))
    assert codes == [204] * 5
    assert [(d["dish_id"], d["restaurant_id"]) for d in me.get("/api/saved").json()] == [(DOSA, "R001")]
    assert other.get("/api/saved").json() == []
    assert me.put("/api/saved/D9999").status_code == 404
    assert me.delete(f"/api/saved/{DOSA}").status_code == me.delete(f"/api/saved/{DOSA}").status_code == 204
    assert me.get("/api/saved").json() == []


def test_saved_dishes_follow_the_profile():
    me = user()
    me.put("/api/saved/D0002").raise_for_status()  # chicken
    me.patch("/api/auth/me", json={"diet": "veg"}).raise_for_status()
    assert me.get("/api/saved").json() == []
    assert me.put("/api/saved/D0002").json()["code"] == "DIET_CONFLICT"
    me.patch("/api/auth/me", json={"diet": "nonveg"}).raise_for_status()
    assert len(me.get("/api/saved").json()) == 1

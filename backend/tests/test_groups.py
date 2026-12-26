"""Group orders: everyone's own rules hold, only the host orders, and the shares add up."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import httpx2
import pytest
from sqlalchemy import update

from app.db.models import GroupOrder, utcnow
from app.db.session import session_scope
from tests.conftest import NewUser, connect, make_token
from tests.test_agent import facts, names, order, orders, say, sign_up, spoken
from tests.test_api import CHICKEN, DOSA, add, assert_error, place

UPMA = "D0003"  # same restaurant as DOSA, contains tree_nut


def start(client: httpx2.Client, restaurant_id: str | None = "R001") -> str:
    response = client.post("/api/groups", json={"restaurant_id": restaurant_id})
    assert response.status_code == 200, response.text
    return response.json()["group_id"]


def want(client: httpx2.Client, group: str, dish_id: str = DOSA, quantity: int = 1) -> httpx2.Response:
    return client.put(f"/api/groups/{group}/dishes/{dish_id}", json={"quantity": quantity})


def view(client: httpx2.Client, group: str) -> dict:
    return client.get(f"/api/groups/{group}").json()


def bill(client: httpx2.Client, group: str) -> httpx2.Response:
    return client.post(f"/api/groups/{group}/preview")


def test_friends_add_dishes_and_the_host_places_one_order(new_user: NewUser):
    host, friend = new_user(name="Asha"), new_user(name="Ravi", city="Mumbai")
    group = start(host)
    assert want(host, group).status_code == 200
    seen = want(friend, group, CHICKEN, 2).json()
    assert [(p["name"], p["is_you"], p["is_host"]) for p in seen["people"]] == [
        ("Asha", False, True), ("Ravi", True, False)
    ]  # fmt: skip
    assert seen["link"] == f"https://shop.example.com/group/{group}"

    preview = bill(host, group).json()
    assert preview["cart"]["total"] == seen["total"] == sum(p["share"] for p in seen["people"])
    first = place(host, preview["confirmation_id"]).json()
    if first["result"] == "second_confirmation_required":
        first = place(host, first["confirmation_id"]).json()
    assert first["result"] == "order_placed"
    assert {i["dish_id"]: i["quantity"] for i in first["order"]["items"]} == {DOSA: 1, CHICKEN: 2}

    theirs = view(friend, group)
    assert theirs["state"] == "ordered" and theirs["order_status"] == "PLACED"
    assert theirs["order_id"] is None  # the order shows the host's address
    assert view(host, group)["order_id"] == first["order"]["order_id"]
    assert friend.get("/api/orders").json() == []
    assert_error(want(friend, group), 409, "GROUP_CLOSED")


def test_each_person_is_held_to_their_own_rules(new_user: NewUser):
    host, friend = new_user(), new_user(diet="veg", allergens=["cashew"])
    group = start(host)
    assert want(host, group, UPMA).status_code == 200
    assert_error(want(friend, group, UPMA), 409, "ALLERGEN_CONFLICT")
    assert_error(want(friend, group, CHICKEN), 409, "DIET_CONFLICT")
    assert want(friend, group, DOSA).status_code == 200


def test_a_changed_profile_stops_the_order_without_telling_why(new_user: NewUser):
    host, friend = new_user(), new_user(name="Ravi")
    group = start(host)
    want(host, group)
    line = want(friend, group, UPMA).json()["people"][1]["items"][0]["line_id"]
    confirmation = bill(host, group).json()["confirmation_id"]
    friend.patch("/api/auth/me", json={"allergens": ["tree_nut"]})
    for refused in (bill(host, group), place(host, confirmation)):
        assert_error(refused, 409, "GROUP_DISH_UNSAFE")
        assert "Ravi" in refused.json()["message"] and "nut" not in refused.json()["message"]
    assert_error(friend.delete(f"/api/groups/{group}/lines/{line}"), 403, "NOT_THE_HOST")
    assert host.delete(f"/api/groups/{group}/lines/{line}").status_code == 200
    assert bill(host, group).status_code == 200


def test_a_dish_added_after_the_bill_voids_it(new_user: NewUser):
    host, friend = new_user(), new_user()
    group = start(host)
    want(host, group)
    confirmation = bill(host, group).json()["confirmation_id"]
    want(friend, group)
    assert_error(place(host, confirmation), 409, "CART_CHANGED")
    # The same food in total, but for other people, is a different order too.
    confirmation = bill(host, group).json()["confirmation_id"]
    want(host, group, quantity=0)
    want(friend, group, quantity=2)
    assert_error(place(host, confirmation), 409, "CART_CHANGED")


def test_only_the_host_can_order_change_the_offer_or_close(new_user: NewUser):
    host, friend = new_user(), new_user()
    group = start(host)
    want(friend, group)
    for refused in (
        bill(friend, group), friend.post(f"/api/groups/{group}/offer"), friend.delete(f"/api/groups/{group}")
    ):  # fmt: skip
        assert_error(refused, 403, "NOT_THE_HOST")
    confirmation = bill(host, group).json()["confirmation_id"]
    assert_error(place(friend, confirmation), 400, "CONFIRMATION_INVALID")
    assert host.delete(f"/api/groups/{group}").status_code == 204
    assert view(friend, group)["state"] == "closed"
    assert_error(place(host, confirmation), 409, "GROUP_CLOSED")
    assert_error(friend.get("/api/groups/made-up"), 404, "GROUP_NOT_FOUND")


def test_shares_add_up_after_an_offer(new_user: NewUser):
    host, friends = new_user(), [new_user(), new_user()]
    group = start(host)
    want(host, group, DOSA)
    for friend, dish in zip(friends, (CHICKEN, UPMA), strict=True):
        want(friend, group, dish)
    seen = host.post(f"/api/groups/{group}/offer").json()
    assert seen["discount"] > 0 and seen["total"] == sum(p["share"] for p in seen["people"])
    assert all(0 < p["share"] <= p["subtotal"] for p in seen["people"])


def test_the_cart_moves_into_the_group_and_one_group_is_open_at_a_time(new_user: NewUser):
    host = new_user()
    add(host, DOSA, 2)
    group = start(host, None)
    assert view(host, group)["people"][0]["items"][0]["quantity"] == 2
    assert host.get("/api/cart").json()["items"] == []
    assert start(host) == start(host, None) == group
    assert_error(host.post("/api/groups", json={"restaurant_id": "R007"}), 409, "GROUP_ALREADY_OPEN")
    assert [g["group_id"] for g in host.get("/api/groups").json()] == [group]
    add(host)  # the user's own cart still works beside it, and can join the group later
    assert host.post("/api/cart/preview").json()["cart"]["total"] == 343
    start(host)
    assert view(host, group)["people"][0]["items"][0]["quantity"] == 3
    assert host.get("/api/cart").json()["items"] == []


def test_a_group_closes_by_itself_after_a_day(new_user: NewUser):
    host = new_user()
    group = start(host)
    with session_scope() as db:
        old = utcnow() - timedelta(days=1, minutes=1)
        db.execute(update(GroupOrder).where(GroupOrder.id == group).values(created_at=old))
    assert view(host, group)["state"] == "closed" and host.get("/api/groups").json() == []
    assert_error(want(host, group), 409, "GROUP_CLOSED")
    assert start(host) != group


def test_the_group_has_a_limit(new_user: NewUser, monkeypatch):
    monkeypatch.setattr("app.domain.groups.MAX_PEOPLE", 2)
    group = start(new_user())
    first = new_user()
    assert want(first, group).status_code == 200
    assert_error(want(new_user(), group), 409, "GROUP_FULL")
    assert want(first, group, CHICKEN).status_code == 200


def test_everyone_adding_at_once_loses_nothing(new_user: NewUser):
    host = new_user()
    group = start(host)
    friends = [new_user() for _ in range(6)]
    with ThreadPoolExecutor(6) as pool:
        assert {r.status_code for r in pool.map(lambda f: want(f, group), friends)} == {200}
        opened = {start(host) for _ in pool.map(lambda _: start(host), range(4))}
    assert len(view(host, group)["people"]) == 7 and opened == {group}


@pytest.mark.anyio
async def test_other_ai_apps_can_run_a_group_order_too():
    async with connect(make_token()) as c, connect(make_token()) as other:
        await c.fails("open_group_order", "GROUP_NEEDS_RESTAURANT")
        await c.fails("preview_group_order", "GROUP_NOT_FOUND")
        await c.ok("add_to_cart", dish_id=DOSA)
        assert (await c.ok("open_group_order"))["people"][0]["items"][0]["dish_id"] == DOSA
        confirmation = (await c.ok("preview_group_order"))["confirmation_id"]
        await other.fails("place_order", "CONFIRMATION_INVALID", confirmation_id=confirmation)
        assert (await c.ok("place_order", confirmation_id=confirmation))["result"] == "order_placed"


# --- through Genie ---


def friend_adds(new_user: NewUser, link: str, dish_id: str = CHICKEN) -> None:
    assert want(new_user(name="Ravi"), link.rsplit("/", 1)[1], dish_id).status_code == 200


def test_genie_shares_the_link_and_orders_after_a_yes(model, user, new_user: NewUser):
    sign_up(user)
    model.steps = [order("mysore masala dosa"), "OK?", ("group_order", {})]
    say(user, "a mysore masala dosa")
    events = say(user, "make it a group order so my friends can join")
    link = spoken(events).split()[-1]
    assert link.startswith("https://shop.example.com/group/")
    in_group = user.get("/api/groups").json()[0]["people"][0]["items"][0]["dish_id"]
    restaurant = user.get("/api/groups").json()[0]["restaurant_id"]
    menu = user.get(f"/api/restaurants/{restaurant}/menu").json()["dishes"]
    friend_adds(new_user, link, next(d["dish_id"] for d in menu if d["dish_id"] != in_group))

    model.steps = ["Here is the bill for everyone. Shall I order?"]
    events = say(user, "Show the group bill")  # a quick reply, so no model decides
    preview = [d for n, d in events if n == "preview"][-1]
    assert len(preview["cart"]["items"]) == 2 and orders(user) == []
    assert facts(model)["bill"]["total_rupees"] == preview["cart"]["total"]
    assert [d for n, d in events if n == "cart"][-1]["items"] == []  # the user's own cart is untouched
    say(user, "yes")
    assert len(orders(user)) == 1


def test_genie_shows_a_new_group_bill_if_a_friend_adds_more(model, user, new_user: NewUser):
    sign_up(user)
    add(user)
    model.steps = [("group_order", {}), "OK?", "It changed, so here is a new bill. OK?"]
    link = spoken(say(user, "start a group order")).split()[-1]
    model.steps = ["OK?", "It changed, so here is a new bill. OK?"]
    say(user, "Show the group bill")
    friend_adds(new_user, link)
    events = say(user, "yes")
    assert "preview" in names(events) and orders(user) == []
    say(user, "yes")
    assert len(orders(user)) == 1


def test_genie_asks_for_a_restaurant_when_there_is_none(model, user):
    sign_up(user)
    model.steps = ["Which restaurant should it be from?"]
    say(user, "start a group order")
    assert "needs a restaurant" in facts(model)["what_happened"][0]["why"]
    model.steps = [order("mysore masala dosa"), "OK?"]
    chips = [d for n, d in say(user, "a mysore masala dosa") if n == "suggestions"][-1]["chips"]
    assert "Start a group order" in chips
    assert "/group/" in spoken(say(user, "Start a group order"))


@pytest.mark.parametrize(
    ("text", "offered"),
    [
        ("order 4 veg biryani for me and my friends", False), ("get me a chicken biryani", False),
        ("dinner for a family of five", False), ("let us do a group order", True),
        ("can my friends each pick their own food?", True), ("send me a link to share", True),
        ("sab dost apna khana khud chunenge", True), ("ग्रुप ऑर्डर करना है", True),
    ],
)  # fmt: skip
def test_the_model_sees_group_orders_only_when_the_user_means_one(model, user, text, offered):
    sign_up(user)
    model.steps = ["Sure."]
    say(user, text)
    tools = {t["function"]["name"] for t in model.requests[0][1]}
    assert ("group_order" in tools) is offered

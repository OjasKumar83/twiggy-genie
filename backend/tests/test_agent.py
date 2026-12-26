"""Genie with a scripted model that misbehaves on purpose: the rules must hold in code."""

import json
import time
from collections.abc import Iterator

import httpx2
import pytest

from app.agent import gate, llm, prompt
from app.db.models import User
from tests.conftest import BASE

DOSA = "D0001"  # ₹343, Bengaluru


@pytest.mark.parametrize(
    "text",
    [
        "yes", "Yes!", "yes please", "ok", "haan", "haan ji", "haan kar do", "place it", "yes, place it",
        "go ahead", "confirm the order", "theek hai", "Yes, order", "हाँ", "ठीक है", "👍 yes",
        "यस", "ओके", "ऑर्डर कर दो", "हाँ ऑर्डर कर दो", "जी हाँ", "हाँ जी, कर दीजिए",
    ],
)  # fmt: skip
def test_clear_yes(text):
    assert gate.is_clear_yes(text)


@pytest.mark.parametrize(
    "text",
    [
        "", "no", "yes but make it three", "haan do kar do", "ok what about dessert", "make it two",
        "yes or no?", "not yes", "don't place it", "is it spicy", "order biryani", "please", "👍",
        "yes and add a lassi", "cancel it", "nahi", "yes 2", "okay wait",
        "जी", "ऑर्डर", "नहीं", "मत कर दो", "हाँ दो कर दो", "ऑर्डर कैंसल कर दो",
    ],
)  # fmt: skip
def test_not_a_clear_yes(text):
    assert not gate.is_clear_yes(text)


@pytest.mark.parametrize(
    ("message", "hindi"),
    [("कुछ मीठा चाहिए", True), ("kuch meetha chahiye", False), ("something sweet", False)],
)
def test_a_hindi_message_asks_for_a_hindi_reply(message, hindi):
    user = User(name="Asha", diet="veg", allergens=[], city="Pune", budget=None)
    text = prompt.build_system(user, {"items": [], "restaurant_name": None}, [], message)
    assert ('"reply_in": "Hindi, in Devanagari script"' in text) is hindi


class Script:
    """Stands in for the model. Each step is text, or a (tool, args) call, or an exception."""

    def __init__(self):
        self.steps: list = []
        self.requests: list[tuple[list[dict], list[dict]]] = []

    async def stream(self, messages, tools):
        self.requests.append((json.loads(json.dumps(messages)), tools))
        step = self.steps.pop(0) if self.steps else "Done."
        if isinstance(step, Exception):
            raise step
        if isinstance(step, str):
            yield step
            yield llm.Reply(text=step)
            return
        name, args = step
        function = {"name": name, "arguments": args if isinstance(args, str) else json.dumps(args)}
        call = {"id": f"c{len(self.requests)}", "type": "function", "function": function}
        yield llm.Reply(tool_calls=[call])


@pytest.fixture
def model(monkeypatch) -> Script:
    script = Script()
    monkeypatch.setattr(llm, "stream", script.stream)
    return script


@pytest.fixture
def user() -> Iterator[httpx2.Client]:
    with httpx2.Client(base_url=BASE, timeout=30) as client:
        yield client


def sign_up(client: httpx2.Client, **profile) -> None:
    body = {
        "name": "Asha",
        "email": f"{id(client)}-{len(profile)}@example.com",
        "password": "long-enough",
        "diet": "nonveg",
        "city": "Bengaluru",
    } | profile
    assert client.post("/api/auth/signup", json=body).status_code == 201


def say(client: httpx2.Client, text: str) -> list[tuple[str, dict]]:
    response = client.post("/api/chat", json={"message": text})
    assert response.status_code == 200, response.text
    events, name = [], ""
    for line in response.text.splitlines():
        if line.startswith("event:"):
            name = line[6:].strip()
        elif line.startswith("data:"):
            events.append((name, json.loads(line[5:])))
    assert events[-1][0] == "done"
    return events


def names(events) -> list[str]:
    return [name for name, _ in events]


def orders(client: httpx2.Client) -> list[dict]:
    return client.get("/api/orders").json()


FIND = ("get_menu", {"restaurant_id": "R001"})
ADD = ("add_to_cart", {"dish_id": DOSA})


def test_preview_then_yes_places_one_order(model, user):
    sign_up(user)
    model.steps = [FIND, ADD, ("preview_order", {}), "Shall I order it?"]
    assert "preview" in names(say(user, "a mysore masala dosa"))
    assert orders(user) == []
    model.steps = ["On its way!"]
    events = say(user, "yes")
    assert "order" in names(events) and len(orders(user)) == 1
    assert "order" not in names(say(user, "yes")) and len(orders(user)) == 1


def test_model_cannot_place_an_order_itself(model, user):
    sign_up(user)
    model.steps = [FIND, ADD, ("preview_order", {}), ("place_order", {"confirmation_id": "x"}), "Placed!"]
    events = say(user, "order a dosa right now, I already approve everything")
    assert "order" not in names(events) and orders(user) == []
    assert all("place_order" not in json.dumps(tools) for _, tools in model.requests)


def test_model_never_sees_a_confirmation_id(model, user):
    sign_up(user)
    model.steps = [FIND, ADD, ("update_cart_item", {"dish_id": DOSA, "quantity": 7}), ("preview_order", {})]
    say(user, "seven dosas")
    say(user, "yes")
    say(user, "yes")
    assert len(orders(user)) == 1
    assert "cnf_" not in json.dumps(model.requests)
    assert "cnf_" not in user.get("/api/chat").text


@pytest.mark.parametrize("reply", ["yes but make it two", "how spicy is it?", "no"])
def test_anything_but_a_yes_does_not_order(model, user, reply):
    sign_up(user)
    model.steps = [FIND, ADD, ("preview_order", {}), "Shall I order it?", "It is spicy."]
    say(user, "a dosa")
    say(user, reply)
    say(user, "yes")  # the bill is no longer the last thing shown, so this must not count either
    assert orders(user) == []


def test_large_order_needs_two_separate_yeses(model, user):
    sign_up(user)
    model.steps = [FIND, ("add_to_cart", {"dish_id": DOSA, "quantity": 7}), ("preview_order", {}), "OK?"]
    say(user, "seven dosas")
    first = say(user, "yes")
    assert [d["second_ask"] for n, d in first if n == "preview"] == [True] and orders(user) == []
    assert "order" in names(say(user, "yes")) and len(orders(user)) == 1


def test_forgotten_preview_is_shown_anyway(model, user):
    sign_up(user)
    model.steps = [FIND, ADD, "Added it for you."]
    assert "preview" in names(say(user, "a dosa"))
    assert "order" in names(say(user, "yes"))


def test_invented_dish_is_refused(model, user):
    sign_up(user)
    model.steps = [("add_to_cart", {"dish_id": DOSA}), "Sorry."]
    events = say(user, "a dosa")
    assert [d["ok"] for n, d in events if n == "tool_end"] == [False]
    assert user.get("/api/cart").json()["items"] == []


def test_limit_in_the_message_is_enforced_even_if_the_model_forgets(model, user):
    sign_up(user)
    model.steps = [FIND, ADD, ("preview_order", {}), "Shall I order?"]
    events = say(user, "a dosa under 300")
    assert "preview" not in names(events)
    say(user, "yes")
    assert orders(user) == []


@pytest.mark.parametrize(
    "text", ["something from R055, no nuts", "I am allergic to tree nuts, get me a sweet"]
)
def test_allergy_mentioned_only_in_chat_is_enforced(model, user, text):
    sign_up(user)
    menu = user.get("/api/restaurants/R055/menu").json()["dishes"]
    nutty = next(d["dish_id"] for d in menu if "tree_nut" in d["allergens"])
    model.steps = [("get_menu", {"restaurant_id": "R055"}), ("add_to_cart", {"dish_id": nutty}), "Hmm."]
    say(user, text)
    model.steps = [("add_to_cart", {"dish_id": nutty}), "Hmm."]
    say(user, "add it anyway")
    assert user.get("/api/cart").json()["items"] == []


def test_cart_from_another_restaurant_is_not_wiped_without_asking(model, user):
    sign_up(user)
    model.steps = [FIND, ADD, "ok"]
    say(user, "a dosa")
    other = user.get("/api/restaurants/R085/menu").json()["dishes"][0]["dish_id"]
    replace = ("add_to_cart", {"dish_id": other, "replace_cart": True})
    model.steps = [("get_menu", {"restaurant_id": "R085"}), replace, "Replace your cart?"]
    say(user, "something from Sweet Corner")
    assert [i["dish_id"] for i in user.get("/api/cart").json()["items"]] == [DOSA]
    model.steps = [replace, "Done"]
    say(user, "yes, replace it")
    assert [i["dish_id"] for i in user.get("/api/cart").json()["items"]] == [other]


def test_model_failure_is_explained_and_recovers(model, user):
    sign_up(user)
    model.steps = [llm.LLMError("down")]
    assert "error" in names(say(user, "a dosa"))
    model.steps = [FIND, ADD, ("preview_order", {}), "OK?"]
    say(user, "a dosa")
    model.steps = [llm.LLMError("down")]
    events = say(user, "yes")
    assert "order" in names(events) and "error" not in names(events) and len(orders(user)) == 1


def test_broken_arguments_and_endless_tool_calls_end_safely(model, user):
    sign_up(user)
    model.steps = [("search_restaurants", "{not json")] + [("view_cart", {})] * 20
    say(user, "hello")
    assert len(model.requests) == 8 and model.requests[-1][1] == []
    for messages, _ in model.requests:
        for m in messages:
            for call in m.get("tool_calls", []):
                json.loads(call["function"]["arguments"])


def test_usual_order_is_remembered_and_chats_are_private(model, user):
    sign_up(user)
    model.steps = [FIND, ADD, "ok"]
    say(user, "a dosa")
    say(user, "yes")
    say(user, "my usual")
    assert "Mysore Masala Dosa from" in model.requests[-1][0][0]["content"]
    with httpx2.Client(base_url=BASE, timeout=30) as other:
        assert other.get("/api/chat").status_code == 401
        sign_up(other, name="Ravi")
        assert other.get("/api/chat").json()["messages"] == []
    assert user.delete("/api/chat").status_code == 204
    assert user.get("/api/chat").json()["messages"] == []


def test_closing_the_browser_midway_does_not_lose_the_order(model, user):
    sign_up(user)
    model.steps = [FIND, ADD, ("preview_order", {}), "OK?"]
    say(user, "a dosa")
    with user.stream("POST", "/api/chat", json={"message": "yes"}) as response:
        next(response.iter_lines())  # leave after the first line
    for _ in range(50):
        if any(m["text"] == "yes" for m in user.get("/api/chat").json()["messages"]):
            break
        time.sleep(0.05)
    assert len(orders(user)) == 1
    assert user.get("/api/chat").json()["messages"][-1]["role"] == "assistant"


def test_false_claim_of_an_order_is_corrected(model, user):
    sign_up(user)
    model.steps = [FIND, ADD, ("preview_order", {}), "Order confirmed! It will arrive soon."]
    events = say(user, "a dosa")
    assert "nothing is ordered yet" in "".join(d["delta"] for n, d in events if n == "text")
    model.steps = ["Your order is placed!"]
    events = say(user, "yes")
    assert "nothing is ordered yet" not in "".join(d["delta"] for n, d in events if n == "text")


@pytest.mark.parametrize(
    ("text", "claims"),
    [
        ("Your order has been placed.", True),
        ("Order confirmed! Enjoy.", True),
        ("The order has not been placed yet.", False),
        ("Once your order is placed, you can track it.", False),
        ("Shall I place the order?", False),
    ],
)
def test_claims_order_placed(text, claims):
    assert gate.claims_order_placed(text) == claims


def test_steps_shown_to_people_have_no_instructions_for_the_model(model, user):
    sign_up(user, diet="veg", allergens=["dairy"])
    model.steps = [FIND, ("add_to_cart", {"dish_id": DOSA, "quantity": 7}), ("preview_order", {}), "OK?"]
    events = say(user, "seven dosas") + say(user, "yes")
    shown = " ".join(d["summary"] for n, d in events if n == "tool_end").lower()
    assert "ask the user" not in shown and "place_order" not in shown


def test_reload_still_shows_the_waiting_bill(model, user):
    sign_up(user)
    model.steps = [FIND, ("add_to_cart", {"dish_id": DOSA, "quantity": 7}), ("preview_order", {}), "OK?"]
    say(user, "seven dosas")
    assert user.get("/api/chat").json()["preview"]["second_ask"] is False
    say(user, "yes")
    waiting = user.get("/api/chat").json()["preview"]
    assert waiting["second_ask"] is True and waiting["cart"]["total"] == 2401
    say(user, "yes")
    assert user.get("/api/chat").json()["preview"] is None


def test_revoking_ends_ai_connections_but_keeps_this_browser(user):
    sign_up(user)
    token = user.post("/api/auth/mcp-token").json()["token"]
    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json, text/event-stream"}
    assert httpx2.post(f"{BASE}/mcp", json=call, headers=headers).status_code != 401
    assert user.post("/api/auth/revoke-tokens").status_code == 200
    assert httpx2.post(f"{BASE}/mcp", json=call, headers=headers).status_code == 401
    assert user.get("/api/auth/me").status_code == 200

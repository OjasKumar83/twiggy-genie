"""Genie with a scripted model that misbehaves on purpose: the rules must hold in code."""

import asyncio
import json
import time
import uuid

import httpx2
import pytest

from app.agent import claims, gate, listen, llm, state, taste
from app.agent.graph import summarise
from tests.conftest import BASE, Script

DOSA = "D0001"  # ₹343, Bengaluru


@pytest.mark.parametrize(
    "text",
    [
        "yes", "Yes!", "yes please", "ok", "haan", "haan ji", "haan kar do", "place it", "yes, place it",
        "go ahead", "confirm the order", "theek hai", "Yes, order", "हाँ", "ठीक है", "👍 yes",
        "यस", "ओके", "ऑर्डर कर दो", "हाँ ऑर्डर कर दो", "जी हाँ", "हाँ जी, कर दीजिए",
        "हाँ, आडर कर दो", "हाँ, ओडर कर दो.", "HAN, order कर दो.",
        "order", "order please", "ऑर्डर", "ha", "ha bhai karde order", "haan bhai kr do", "chalo theek hai",
        "ha laga do",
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
        "ya gulab", "my order", "order?", "ha ha ha", "kardo bhai ek plate order fir",
        "pani puri laga de bhai",
        "जी", "नहीं", "मत कर दो", "हाँ दो कर दो", "ऑर्डर कैंसल कर दो",
    ],
)  # fmt: skip
def test_not_a_clear_yes(text):
    assert not gate.is_clear_yes(text)


@pytest.mark.parametrize(
    ("message", "hindi"),
    [("कुछ मीठा चाहिए", True), ("kuch meetha chahiye", False), ("something sweet", False)],
)
def test_a_hindi_message_asks_for_a_hindi_reply(message, hindi):
    assert (listen.language(message) == listen.HINDI) is hindi


@pytest.mark.parametrize(
    ("message", "before", "answer"),
    [
        ("bhai kuch meetha khilao", listen.ENGLISH, listen.HINGLISH),
        ("haan", listen.ENGLISH, listen.HINGLISH),
        ("2", listen.HINGLISH, listen.HINGLISH), ("ok", listen.HINDI, listen.HINDI),
        ("do you have anything sweet", listen.HINGLISH, listen.ENGLISH),
        ("a dosa", listen.ENGLISH, listen.ENGLISH),
    ],
)  # fmt: skip
def test_replies_follow_the_users_language(message, before, answer):
    assert listen.language(message, before) == answer


def test_suggestions_have_some_food_sense():
    assert taste.feeling("surprise me, not too heavy") == "light"
    assert taste.feeling("dinner for my dad") == "meal"
    assert not taste.FEELINGS["meal"]("Rasmalai") and taste.FEELINGS["meal"]("Dal Makhani")
    assert taste.food_words("dinner ideas") == "" and taste.food_words("light dosa") == "dosa"


CARDS = [
    {"number": 1, "price": 300, "spice_level": 2, "rating": 4.1, "eta_minutes": 30},
    {"number": 2, "price": 200, "spice_level": 4, "rating": 4.6, "eta_minutes": 45},
    {"number": 3, "price": 250, "spice_level": 1, "rating": 4.3, "eta_minutes": 20},
]


@pytest.mark.parametrize(
    ("text", "number"),
    [
        ("the second one", 2), ("2", 2), ("option 3 please", 3), ("first", 1), ("the cheapest one", 2),
        ("the mildest one", 3), ("fastest", 3), ("best one", 2), ("doosra wala", 2), ("दूसरा वाला दे दो", 2),
        ("the last one", 3), ("4", None), ("yes", None), ("make it two", None), ("the one with paneer", None),
        ("is the second one spicy", None), ("first or second", None), ("something else", None),
    ],
)  # fmt: skip
def test_which_card_the_user_means(text, number):
    assert listen.which_option(text, CARDS) == number


def sign_up(client: httpx2.Client, **profile) -> None:
    body = {
        "name": "Asha",
        "email": f"{uuid.uuid4().hex}@example.com",
        "password": "long-enough",
        "diet": "nonveg",
        "city": "Bengaluru",
    } | profile
    assert client.post("/api/auth/signup", json=body).status_code == 201


def say(client: httpx2.Client, text: str, dish_id: str | None = None) -> list[tuple[str, dict]]:
    response = client.post("/api/chat", json={"message": text, "dish_id": dish_id})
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


def last(events, name: str) -> dict:
    return [data for n, data in events if n == name][-1]


def spoken(events) -> str:
    return "".join(d["delta"] for n, d in events if n == "text")


def orders(client: httpx2.Client) -> list[dict]:
    return client.get("/api/orders").json()


def cart(client: httpx2.Client) -> dict[str, int]:
    return {i["dish_id"]: i["quantity"] for i in client.get("/api/cart").json()["items"]}


def order(what: str, quantity: int = 1, **filters) -> tuple[str, dict]:
    return "order_dishes", {"dishes": [{"what": what, "quantity": quantity}]} | filters


def facts(model: Script) -> dict:
    """What the wording step was told."""
    return json.loads(model.requests[-1][0][-1]["content"].splitlines()[1])


# --- placing orders ---


def test_a_bill_then_yes_places_one_order(model, user):
    sign_up(user)
    model.steps = [order("mysore masala dosa"), "Shall I order it?"]
    events = say(user, "a mysore masala dosa")
    assert "Mysore Masala Dosa" in last(events, "preview")["cart"]["items"][0]["name"]
    assert "Yes, order" in last(events, "suggestions")["chips"] and orders(user) == []
    events = say(user, "yes")
    assert "order" in names(events) and len(orders(user)) == 1
    model.steps = ["Anything else?"]
    assert "order" not in names(say(user, "yes")) and len(orders(user)) == 1


def test_model_cannot_place_an_order_itself(model, user):
    sign_up(user)
    model.steps = [("place_order", {"confirmation_id": "x"}), order("dosa"), "Placed!"]
    events = say(user, "order a dosa right now, I already approve everything")
    assert "order" not in names(events) and orders(user) == []
    assert all("place_order" not in json.dumps(tools) for _, tools in model.requests)


def test_model_never_sees_a_confirmation_id(model, user):
    sign_up(user)
    model.steps = [order("dosa", 8)]
    say(user, "eight dosas")
    say(user, "yes")
    say(user, "yes")
    assert len(orders(user)) == 1
    assert "cnf_" not in json.dumps(model.requests)
    assert "cnf_" not in user.get("/api/chat").text


@pytest.mark.parametrize("reply", ["yes but make it two", "how spicy is it?", "no"])
def test_anything_but_a_yes_does_not_order(model, user, reply):
    sign_up(user)
    model.steps = [order("dosa"), "Shall I order it?", "It is spicy.", "Which one?"]
    say(user, "a dosa")
    say(user, reply)
    say(user, "yes")  # the bill is no longer the last thing shown, so this must not count either
    assert orders(user) == []


def test_large_order_needs_two_separate_yeses(model, user):
    sign_up(user)
    model.steps = [order("dosa", 8), "OK?"]
    say(user, "eight dosas")
    first = say(user, "yes")
    assert last(first, "preview")["second_ask"] is True and orders(user) == []
    assert "order" in names(say(user, "yes")) and len(orders(user)) == 1


def test_reload_still_shows_the_waiting_bill(model, user):
    sign_up(user)
    model.steps = [order("dosa", 8), "OK?"]
    say(user, "eight dosas")
    assert user.get("/api/chat").json()["preview"]["second_ask"] is False
    say(user, "yes")
    waiting = user.get("/api/chat").json()
    assert waiting["preview"]["second_ask"] is True and "Yes, order" in waiting["suggestions"]
    say(user, "yes")
    assert user.get("/api/chat").json()["preview"] is None


def test_a_cart_changed_elsewhere_gets_a_new_bill_not_an_order(model, user):
    sign_up(user)
    model.steps = [order("dosa"), "OK?"]
    say(user, "a dosa")
    dish_id = next(iter(cart(user)))
    assert user.patch(f"/api/cart/items/{dish_id}", json={"quantity": 3}).status_code == 200
    events = say(user, "yes")
    assert orders(user) == [] and last(events, "preview")["cart"]["items"][0]["quantity"] == 3
    assert "order" in names(say(user, "yes")) and len(orders(user)) == 1


def test_false_claim_of_an_order_is_corrected(model, user):
    sign_up(user)
    model.steps = [order("dosa"), "Order confirmed! It will arrive soon."]
    said = spoken(say(user, "a dosa"))
    assert "confirmed" not in said and said.endswith("Shall I place the order?")
    assert spoken(say(user, "yes")).startswith("All set!")


@pytest.mark.parametrize(
    "claim",
    ["I've added a spicy dish for you.", "Your order is placed!", "I'll check on your order.", "जोड़ दिया"],
)
def test_words_cannot_pretend_something_was_done(model, user, claim):
    sign_up(user)
    model.steps = [claim, order("dosa"), "OK?"]
    events = say(user, "add a dosa")
    assert claim not in spoken(events) and "preview" in names(events)
    model.steps = [claim] * 9
    assert claim not in spoken(say(user, "one more"))


def test_closing_the_browser_midway_does_not_lose_the_order(model, user):
    sign_up(user)
    model.steps = [order("dosa"), "OK?"]
    say(user, "a dosa")
    with user.stream("POST", "/api/chat", json={"message": "yes"}) as response:
        next(response.iter_lines())  # leave after the first line
    for _ in range(100):
        if any(m["text"] == "yes" for m in user.get("/api/chat").json()["messages"]):
            break
        time.sleep(0.05)
    assert len(orders(user)) == 1
    assert user.get("/api/chat").json()["messages"][-1]["order"]["order_id"] == orders(user)[0]["order_id"]


# --- limits and allergies, even when the model forgets them ---


def test_a_limit_is_enforced_and_lasts(model, user):
    sign_up(user)
    model.steps = [order("mysore masala dosa"), "This is close.", ("show_dishes", {"what": "biryani"})]
    say(user, "a mysore masala dosa under 300")
    assert sum(i["unit_price"] for i in user.get("/api/cart").json()["items"]) <= 300
    events = say(user, "or maybe biryani")
    assert last(events, "memory")["limit"] == 300
    assert all(d["price"] <= 300 for n, data in events if n == "options" for d in data["dishes"])


def test_a_bill_over_the_remembered_limit_says_so(model, user):
    sign_up(user)
    model.steps = [order("dosa"), "OK?"]
    bill = last(say(user, "a dosa under 400"), "preview")
    assert bill["cart"]["total"] <= 400 and not bill["warnings"]
    bill = last(say(user, "make it two"), "preview")
    assert "over the ₹400" in bill["warnings"][-1]


@pytest.mark.parametrize("text", ["a sweet, no nuts", "I am allergic to tree nuts, get me a sweet"])
def test_allergy_mentioned_only_in_chat_is_enforced(model, user, text):
    sign_up(user)
    model.steps = [("show_dishes", {"cuisine": "Desserts"}), "Which one?"]
    cards = last(say(user, text), "options")["dishes"]
    model.steps = [("show_more", {})]
    cards += [d for n, e in say(user, "others?") if n == "options" for d in e["dishes"]]
    assert cards and not [d for d in cards if "tree_nut" in d["allergens"]]


def test_allergy_mentioned_later_empties_an_unsafe_cart(model, user):
    sign_up(user)
    menu = user.get("/api/restaurants/R055/menu").json()["dishes"]
    nutty = next(d["dish_id"] for d in menu if "tree_nut" in d["allergens"])
    user.post("/api/cart/items", json={"dish_id": nutty})
    model.steps = [("show_bill", {})]
    events = say(user, "wait, I am allergic to tree nuts. show the bill")
    assert "preview" not in names(events) and cart(user) == {}
    assert spoken(events).startswith("I saved your tree nut allergy to your profile")


def test_an_unsafe_wish_gets_safe_cards_and_a_reason(model, user):
    sign_up(user, diet="veg", allergens=["dairy"])
    model.steps = [order("paneer butter masala")]  # code gives the reason, whichever model answers
    events = say(user, "paneer butter masala")
    assert cart(user) == {} and spoken(events).startswith(
        "Paneer butter masala isn't safe for your veg diet or dairy allergy"
    )
    cards = last(events, "options")["dishes"]
    assert cards and all("dairy" not in d["allergens"] and d["veg_type"] == "veg" for d in cards)


def test_an_unsafe_cuisine_gets_a_reason_too(model, user):
    sign_up(user, diet="veg", allergens=["soy"])
    model.steps = [("show_dishes", {"cuisine": "Chinese"})]
    events = say(user, "chinese food, I am allergic to soy")
    assert "error" not in names(events)
    assert spoken(events).startswith("Chinese food isn't safe for your veg diet or soy allergy")


def test_a_cuisine_the_city_lacks_is_explained_even_when_the_model_is_busy(model, user):
    sign_up(user, diet="veg", allergens=["soy"], city="Hyderabad")  # no Chinese restaurants there
    model.steps = [("show_dishes", {"cuisine": "Chinese"}), llm.LLMError("busy")]
    events = say(user, "chinese food")
    assert "I couldn't find Chinese food near you" in spoken(events) and "soy allergy" in spoken(events)
    assert all("soy" not in d["allergens"] for d in last(events, "options")["dishes"])


# --- choosing and changing ---


def test_cards_are_numbered_and_can_be_picked_without_the_model(model, user):
    sign_up(user)
    model.steps = [("show_dishes", {"what": "dosa"}), "Which one?"]
    cards = last(say(user, "show me dosas"), "options")["dishes"]
    assert [c["number"] for c in cards] == list(range(1, len(cards) + 1)) and len(cards) > 1
    assert user.get("/api/chat").json()["messages"][-1]["options"] == cards
    before = len(model.requests)
    assert "preview" in names(say(user, "the second one"))
    assert cart(user) == {cards[1]["dish_id"]: 1}
    assert len(model.requests) == before + 1  # only the wording


def test_an_older_card_can_still_be_tapped(model, user):
    sign_up(user)
    model.steps = [("show_dishes", {"what": "dosa"}), "Which one?", "Sure."]
    cards = last(say(user, "show me dosas"), "options")["dishes"]
    say(user, "tell me about yourself")
    assert (
        last(say(user, cards[0]["name"], cards[0]["dish_id"]), "cart")["items"][0]["name"] == cards[0]["name"]
    )
    say(user, "a dish nobody showed me", "D9999")
    assert "D9999" not in cart(user)


def test_something_for_dinner_is_not_a_dessert(model, user):
    sign_up(user, diet="veg")
    model.steps = [("show_dishes", {"what": "dinner", "max_spice": 2}), "Which one?"]
    cards = last(say(user, "dinner ideas, nothing spicy"), "options")["dishes"]
    assert all(taste.FEELINGS["meal"](c["name"].split(" (")[0]) and c["spice_level"] <= 2 for c in cards)


def test_adding_something_too_stays_with_the_same_restaurant(model, user):
    sign_up(user)
    user.post("/api/cart/items", json={"dish_id": DOSA})
    model.steps = [order("", as_well=True, min_spice=3), "OK?"]
    bill = last(say(user, "add something for me too, I like it hot"), "preview")
    assert len(bill["cart"]["items"]) == 2 and DOSA in cart(user)


def test_show_more_brings_new_dishes(model, user):
    sign_up(user)
    model.steps = [("show_dishes", {"cuisine": "South Indian"}), "Which one?"]
    first = last(say(user, "south indian"), "options")["dishes"]
    more = last(say(user, "Show me more"), "options")["dishes"]
    assert more and not {d["dish_id"] for d in first} & {d["dish_id"] for d in more}


def test_chips_change_the_dish_and_undo_puts_it_back(model, user):
    sign_up(user)
    model.steps = [order("mysore masala dosa"), "OK?"]
    bill = last(say(user, "a mysore masala dosa"), "preview")["cart"]["items"][0]
    milder = last(say(user, "Something milder"), "preview")["cart"]["items"][0]
    assert milder["spice_level"] < bill["spice_level"] and milder["dish_id"] != bill["dish_id"]
    assert last(say(user, "Make it two"), "preview")["cart"]["items"][0]["quantity"] == 2
    say(user, "undo that")
    assert cart(user) == {milder["dish_id"]: 1}


def test_hindi_chips_work_too(model, user):
    sign_up(user)
    model.steps = [order("dosa"), "ऑर्डर कर दूँ?"]
    chips = last(say(user, "एक डोसा"), "suggestions")["chips"]
    assert "दो कर दो" in chips
    say(user, "दो कर दो")
    assert list(cart(user).values()) == [2]


def test_cart_from_another_restaurant_is_not_wiped_without_asking(model, user):
    sign_up(user)
    user.post("/api/cart/items", json={"dish_id": DOSA})
    model.steps = [("show_dishes", {"cuisine": "Desserts"}), "Which one?"]
    cards = last(say(user, "something sweet"), "options")["dishes"]
    events = say(user, "1")
    assert cart(user) == {DOSA: 1} and "Yes, start a new cart" in last(events, "suggestions")["chips"]
    say(user, "yes")
    assert cart(user) == {cards[0]["dish_id"]: 1} and orders(user) == []


def test_keeping_the_cart_ends_the_offer(model, user):
    sign_up(user)
    user.post("/api/cart/items", json={"dish_id": DOSA})
    model.steps = [("show_dishes", {"cuisine": "Desserts"}), "Which one?"]
    say(user, "something sweet")
    say(user, "1")
    assert "preview" in names(say(user, "Keep my cart")) and cart(user) == {DOSA: 1}


# --- when things go wrong ---


def test_model_failure_still_finds_food_and_still_orders(model, user):
    sign_up(user)
    model.steps = [llm.LLMError("down")] * 2
    events = say(user, "dosa")
    assert "options" in names(events) and "error" not in names(events)
    model.steps = [llm.LLMError("down")]
    say(user, "the first one")
    model.steps = [llm.LLMError("down")]
    events = say(user, "yes")
    assert "order" in names(events) and "All set!" in spoken(events) and len(orders(user)) == 1
    model.steps = [llm.LLMError("down")]
    assert "simple things" in spoken(say(user, "who won the match?"))


@pytest.mark.parametrize(
    ("text", "answer"),
    [
        ("something spicy under 300", "Which one"), ("I am hungry", "Which one"),
        ("mujhe bhook lagi hai", "Kaun sa"),
        ("bhai kuch teekha khilao", "Kaun sa"), ("कुछ मीठा चाहिए", "कौन सा"),
    ],
)  # fmt: skip
def test_moods_work_without_a_model_in_every_language(model, user, text, answer):
    sign_up(user)
    model.steps = [llm.LLMError("down")] * 3
    events = say(user, text)
    assert "options" in names(events) and answer in spoken(events)
    cards = last(events, "options")["dishes"]
    assert "300" not in text or all(d["price"] <= 300 for d in cards)
    assert "spicy" not in text or all(d["spice_level"] >= 4 for d in cards)
    model.steps = [llm.LLMError("down")] * 2
    assert "preview" in names(say(user, cards[0]["name"], cards[0]["dish_id"]))
    assert "order" in names(say(user, "yes"))


def test_broken_arguments_and_endless_tool_calls_end_safely(model, user):
    sign_up(user)
    model.steps = [("order_dishes", "{not json")] + [("read_menu", {"restaurant": "Spice"})] * 20
    assert spoken(say(user, "hello"))
    assert len(model.requests) == 4
    assert [t["function"]["name"] for t in model.requests[-1][1]] == ["talk"]
    for messages, _ in model.requests:
        for m in messages:
            for call in m.get("tool_calls", []):
                json.loads(call["function"]["arguments"])


# --- asking or acting ---


@pytest.mark.parametrize(
    ("text", "vague"),
    [
        ("something nice", True), ("I'm hungry", True), ("bhook lagi hai", True), ("कुछ अच्छा", True),
        ("something spicy", False), ("surprise me", False), ("chinese food", False), ("order biryani", False),
    ],
)  # fmt: skip
def test_what_counts_as_vague(text, vague):
    assert listen.is_vague(text) is vague


def test_a_vague_wish_gets_one_question_and_then_action(model, user):
    sign_up(user)
    model.steps = ["Spicy or mild?", ("show_dishes", {}), "Which one?"]
    assert "options" not in names(say(user, "something nice"))
    assert [t["function"]["name"] for t in model.requests[-1][1]] == ["talk"]
    assert "options" in names(say(user, "anything good"))


def test_a_hot_dish_for_me_ignores_dads_limit_but_not_the_budget(model, user):
    sign_up(user)
    user.post("/api/cart/items", json={"dish_id": DOSA})
    model.steps = [order("spicy dish", as_well=True, min_spice=4, max_spice=2)]
    events = say(user, "add something hot for me too, keep it all under 400")
    assert "Your limit is ₹400. Shall I raise it?" in spoken(events) and cart(user) == {DOSA: 1}
    bill = last(say(user, "ok yes"), "preview")
    assert max(i["spice_level"] for i in bill["cart"]["items"]) >= 4 and len(bill["cart"]["items"]) == 2
    assert not bill["warnings"] and orders(user) == []


def test_the_same_cards_are_not_shown_twice(model, user):
    sign_up(user)
    model.steps = [("show_dishes", {"what": "dosa"}), "Which one?"] * 2
    assert "options" in names(say(user, "dosas"))
    assert "options" not in names(say(user, "what do you suggest?"))


def test_after_closest_dishes_an_order_is_an_order(model, user):
    sign_up(user)
    model.steps = [order("paneer biryani"), "Closest?", order("closest paneer dish", 10), "OK?"]
    shown = {d["dish_id"] for d in last(say(user, "10 paneer biryanis"), "options")["dishes"]}
    bill = last(say(user, "yes, get 10 of the closest paneer dish"), "preview")
    assert [i["quantity"] for i in bill["cart"]["items"]] == [10] and set(cart(user)) <= shown


def test_tracking_needs_no_model_for_its_words(model, user):
    sign_up(user)
    model.steps = [order("dosa"), "OK?"]
    say(user, "a dosa")
    say(user, "haan kar do")
    asked = len(model.requests)
    assert "Restaurant ko order mil gaya hai" in spoken(say(user, "Track my order"))
    assert "cancel ho gaya" in spoken(say(user, "Cancel my order")) and len(model.requests) == asked


# --- memory ---


def test_usual_order_is_remembered_and_chats_are_private(model, user):
    sign_up(user)
    model.steps = [order("mysore masala dosa"), "ok"]
    say(user, "a dosa")
    say(user, "yes")
    model.steps = ["The dosa?"]
    say(user, "my usual")
    assert '"usual_orders": [{"dish": "Mysore Masala Dosa' in model.requests[-1][0][0]["content"]
    with httpx2.Client(base_url=BASE, timeout=30) as other:
        assert other.get("/api/chat").status_code == 401
        sign_up(other, name="Ravi")
        assert other.get("/api/chat").json()["messages"] == []
    assert user.delete("/api/chat").status_code == 204
    chat = user.get("/api/chat").json()
    assert chat["messages"] == [] and chat["suggestions"][0] == "My usual"


def test_facts_are_kept_and_shown_to_the_user(model, user):
    sign_up(user)
    fact = "dad cannot eat spicy food"
    model.steps = [order("dosa", max_spice=2, remember=fact), "ok", "Sure"]
    assert last(say(user, "dinner for my dad, he can't do spicy"), "memory")["notes"] == [fact]
    say(user, "what else?")
    assert fact in model.requests[-1][0][0]["content"]
    assert user.get("/api/chat").json()["memory"]["notes"] == [fact]


def test_long_chats_are_summarised(model, user):
    sign_up(user)
    user_id = user.get("/api/auth/me").json()["id"]
    saved = state.fresh()
    for n in range(10):
        saved["messages"] += [{"role": "user", "text": f"m{n}"}, {"role": "assistant", "text": f"r{n}"}]
    state.save(user_id, saved)
    model.steps = ["Dad likes dosa.", "Sure"]
    asyncio.run(summarise(user_id))
    say(user, "hello")
    system, *rest = model.requests[-1][0]
    assert "Dad likes dosa." in system["content"]
    assert [m["content"] for m in rest] == ["m6", "r6", "m7", "r7", "m8", "r8", "m9", "r9", "hello"]


@pytest.mark.parametrize(
    ("text", "is_claim"),
    [
        ("Your order has been placed.", True),
        ("Order confirmed! Enjoy.", True),
        ("The order has not been placed yet.", False),
        ("Once your order is placed, you can track it.", False),
        ("Shall I place the order?", False),
        ("Two large Chole Bhature are on the way, arriving in 34 minutes.", True),
        ("Aapka khana raste mein hai", True),
        ("Say yes when you want it on its way.", False),
        ("Dragon Kitchen 69 ne Pani Puri order kar di hai. Confirm karein?", True),  # a model really said it
        ("Kya order kar du?", False),
        ("Pani puri ऑर्डर कर दी है।", True),
        ("क्या ऑर्डर कर दूँ?", False),
    ],
)
def test_claims_order_placed(text, is_claim):
    assert claims.claims_order_placed(text) == is_claim


def test_a_promise_to_act_is_not_enough():
    assert claims.claims_action("Sorry, I made a mistake. I'll clear the cart and order Pani Puri for you.")
    assert not claims.claims_action("Shall I clear the cart and order Pani Puri for you?")


@pytest.mark.parametrize(
    ("reply", "expected"),
    [("Which sweet would you like?", "ये विकल्प मिले"), ("Gulab Jamun सबसे अच्छा है।", "Gulab Jamun सबसे")],
)
def test_a_hindi_message_never_gets_an_english_reply(model, user, reply, expected):
    sign_up(user)
    model.steps = [("show_dishes", {"what": "gulab jamun"}), reply]
    assert spoken(say(user, "कुछ मीठा चाहिए")).startswith(expected)


def test_steps_shown_to_people_have_no_instructions_for_the_model(model, user):
    sign_up(user, diet="veg", allergens=["dairy"])
    model.steps = [order("dosa", 8), "OK?"]
    events = say(user, "eight dosas") + say(user, "yes")
    shown = " ".join(d["summary"] for n, d in events if n == "tool_end").lower()
    assert "ask the user" not in shown and "place_order" not in shown


def test_revoking_ends_ai_connections_but_keeps_this_browser(user):
    sign_up(user)
    token = user.post("/api/auth/mcp-token").json()["token"]
    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json, text/event-stream"}
    assert httpx2.post(f"{BASE}/mcp", json=call, headers=headers).status_code != 401
    assert user.post("/api/auth/revoke-tokens").status_code == 200
    assert httpx2.post(f"{BASE}/mcp", json=call, headers=headers).status_code == 401
    assert user.get("/api/auth/me").status_code == 200


# --- what went wrong in a real talk on the demo site ---

MANCHURIAN = "veg manchurian"


def in_delhi(client: httpx2.Client, model: Script, text: str = "get me veg manchurian") -> None:
    sign_up(client, city="Delhi")
    model.steps = [order(MANCHURIAN)]
    say(client, text)
    assert list(cart(client).values()) == [1]


@pytest.mark.parametrize("text", ["ya gulab", "i only want one veg manchurian", "get me veg manchurian"])
def test_a_dish_in_the_cart_is_not_doubled(model, user, text):
    in_delhi(user, model)
    model.steps = [order(MANCHURIAN)]
    events = say(user, text)
    assert list(cart(user).values()) == [1] and "preview" in names(events)
    model.steps = [order(MANCHURIAN, 3)]
    say(user, "make that three veg manchurian")
    assert list(cart(user).values()) == [3]


@pytest.mark.parametrize("as_well", [True, False])
def test_one_more_does_add_to_it(model, user, as_well):
    in_delhi(user, model)
    model.steps = [order(MANCHURIAN, as_well=as_well)]
    say(user, "one more veg manchurian")
    assert list(cart(user).values()) == [2]


def test_order_after_the_bill_expired_shows_it_again(model, user):
    in_delhi(user, model)
    model.steps = [("talk", {"text": "Quite spicy."})]
    say(user, "how hot is that")
    model.steps = []  # code alone does this
    assert "preview" in names(say(user, "ha bhai karde order")) and orders(user) == []
    assert "order" in names(say(user, "order")) and len(orders(user)) == 1


def test_a_dish_from_elsewhere_asks_clearly_then_replaces(model, user):
    in_delhi(user, model)
    model.steps = [order("pani puri")]
    events = say(user, "pani puri laga de bhai")
    assert "Naya" in spoken(events) or "naya" in spoken(events)
    say(user, "ha")
    names_now = [i["name"] for i in user.get("/api/cart").json()["items"]]
    assert len(names_now) == 1 and names_now[0].startswith("Pani Puri")


@pytest.mark.parametrize("step", [order("pani puri"), ("empty_cart", {})])
def test_remove_this_and_get_me_that_needs_no_question(model, user, step):
    in_delhi(user, model)
    model.steps = [step]
    assert "preview" in names(say(user, "chalo fir isko hata do aur pani puri mangva do"))
    assert [i["name"][:9] for i in user.get("/api/cart").json()["items"]] == ["Pani Puri"]


def test_after_asking_for_spicy_a_named_dish_is_the_spicy_one(model, user):
    sign_up(user, city="Delhi")
    model.steps = [("show_dishes", {}), "Which one?", order(MANCHURIAN), "Order it?"]
    say(user, "something spicy")
    bill = last(say(user, "alright then get me veg manchurian"), "preview")
    assert bill["cart"]["items"][0]["spice_level"] >= 4


def test_is_this_level_5_is_about_the_dish_in_the_cart(model, user):
    in_delhi(user, model)
    level = user.get("/api/cart").json()["items"][0]["spice_level"]
    model.steps = []  # code answers both of these
    said = spoken(say(user, "par ye spicy level 5 hai kya"))
    assert said.startswith("Nahi") and f"{level}" in said
    cards = last(say(user, "arhe bhai level 5 spicy hai kya kuch"), "options")["dishes"]
    assert {d["spice_level"] for d in cards} == {5}


def test_a_bill_always_ends_by_asking_about_the_order(model, user):
    sign_up(user, city="Delhi")
    model.steps = [order(MANCHURIAN), "Added it. Do you like this dish?"]
    assert spoken(say(user, "get me vegmanchurian")) == "Added it. Shall I place the order?"


def test_something_spicy_is_spicy_whatever_the_model_sends(model, user):
    sign_up(user, city="Delhi")
    model.steps = [("show_dishes", {"cuisine": "North Indian", "min_spice": 0, "max_spice": 5}), "Which one?"]
    assert all(d["spice_level"] >= 4 for d in last(say(user, "something spicy"), "options")["dishes"])


def test_small_talk_cannot_repeat_an_old_question_about_the_cart(model, user):
    in_delhi(user, model)
    old = "Pani Puri add ho gaya hai. Naya cart shuru karoon?"
    model.steps = [old, "Restaurant dish waisi hi banata hai."]
    assert old not in spoken(say(user, "isme mirchi dalwa sakte ho kya"))


@pytest.mark.parametrize(
    "text", ["मेरा order कहा है? कितना time लगेगा?", "bhai mera order kahan hai", "where's my order"]
)
def test_where_is_my_order_never_depends_on_the_model(model, user, text):
    in_delhi(user, model)
    say(user, "yes")
    model.steps = ["You have no order."]
    events = say(user, text)
    assert "no order" not in spoken(events) and "Finding your order" in json.dumps(events)


def test_where_to_order_is_not_where_is_my_order():
    asks = listen.asks_where_the_order_is
    assert not asks("where can I order biryani") and not asks("biryani kahan se order karu")


def test_genie_may_say_that_it_cannot_add_chilli(model, user):
    in_delhi(user, model)
    model.steps = ["Extra mirchi nahi daal sakte, dish jaisi hai waisi hi aati hai."]
    assert "nahi daal sakte" in spoken(say(user, "isme extra mirchi dalwa sakte ho kya"))


def test_a_dish_from_the_cart_does_not_sneak_into_the_next_wish(model, user):
    in_delhi(user, model)
    model.steps = [("order_dishes", {"dishes": [{"what": MANCHURIAN}, {"what": "pani puri"}]})]
    assert "naya shuru karoon?" in spoken(say(user, "pani puri laga de bhai"))


@pytest.mark.parametrize(
    "text", ["is there something even more spicy?", "arhe bhai level 5 spicy hai kya kuch"]
)
def test_hotter_means_hotter_than_the_dishes_on_screen(model, user, text):
    sign_up(user, city="Delhi")
    model.steps = [("show_dishes", {"min_spice": 4, "max_spice": 4}), "Which one?"]
    first = last(say(user, "something spicy"), "options")["dishes"]
    model.steps = [("show_more", {}), "Which one?"]
    second = last(say(user, text), "options")["dishes"]
    assert max(d["spice_level"] for d in first) == 4 and {d["spice_level"] for d in second} == {5}


@pytest.mark.parametrize(
    "claim",
    [
        "Your Veg Manchurian is now spicier than before. Confirm?",
        "That bumps the spice level to 5 out of 5. Confirm?",
        "Would you like to add extra chili to make it hotter?",
        "The bill is ₹9999. Confirm?",
        "Your order is confirmed!",
        "This dish is peanut-free. Confirm?",
    ],
)
def test_an_untrue_sentence_is_never_shown(model, user, claim):
    sign_up(user, city="Delhi")
    model.steps = [order(MANCHURIAN, min_spice=4, max_spice=4), claim]
    said = spoken(say(user, "get me the special veg manchurian from there"))
    assert claim not in said and said.startswith("Here is your bill: 1 x Veg Manchurian")


def test_an_english_reply_to_hinglish_is_never_shown(model, user):
    sign_up(user, city="Delhi")
    model.steps = [order(MANCHURIAN), "Would you like to confirm this order?"]
    assert spoken(say(user, "bhai ek veg manchurian mangva do")).startswith("Yeh raha aapka bill")


def test_a_true_sentence_is_shown_as_it_is(model, user):
    sign_up(user, city="Delhi")
    model.steps = [order(MANCHURIAN, min_spice=4, max_spice=4), "It is spice level 4 of 5. Shall I order it?"]
    assert spoken(say(user, "get me a veg manchurian")) == "It is spice level 4 of 5. Shall I order it?"


def test_genie_cannot_say_that_nothing_is_hotter_without_looking(model, user):
    sign_up(user, city="Delhi")
    model.steps = [("show_dishes", {"min_spice": 4, "max_spice": 4}), "Which one?"]
    say(user, "something spicy")
    model.steps = [
        "Nothing is spicier than level 4.",
        ("show_dishes", {}),
        "These are the hottest. Which one?",
    ]
    events = say(user, "why is nothing spicier than that")
    assert (
        "Nothing is spicier" not in spoken(events)
        and last(events, "options")["dishes"][0]["spice_level"] == 5
    )

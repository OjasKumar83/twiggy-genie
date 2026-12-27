"""What an audit of the demo site found on 27 December 2026: "no", rules said in the chat, honest answers."""

import httpx2
import pytest

from app.agent import claims, gate, listen, llm, words
from app.domain import guardrails, menus, query
from tests.test_agent import cart, last, names, order, orders, say, sign_up, spoken

LEMON, DOSA_WORDS = "Lemon Rice", "masala dosa"


def fill(client: httpx2.Client, dish: str, city: str = "Bengaluru") -> str:
    """Put a dish in the cart the way the website does."""
    found = next(
        d for r in menus.in_city(city) if r.is_open for d in r.dishes if d.name.partition(" (")[0] == dish
    )
    assert client.post("/api/cart/items", json={"dish_id": found.id}).status_code == 200
    return found.id


def profile(client: httpx2.Client) -> dict:
    return client.get("/api/auth/me").json()


# --- 1. a clear no ---


@pytest.mark.parametrize(
    "text",
    ["no", "no wait", "no, I don't want it", "cancel that", "cancel the order", "not now", "stop", "nahi",
     "rehne do", "nahi chahiye", "रहने दो", "नहीं", "don't order it", "forget it", "hold on"],
)  # fmt: skip
def test_no_withdraws_the_bill_and_a_later_yes_orders_nothing(model, user, text):
    sign_up(user)
    model.steps = [order(DOSA_WORDS), "Shall I place the order?"]
    say(user, "get me a masala dosa")
    asked = len(model.requests)
    events = say(user, text)
    assert len(model.requests) == asked and "preview" not in names(events)  # code alone, and no bill again
    assert spoken(events) == words.declined("bill", listen.language(text))
    assert cart(user) and user.get("/api/chat").json()["preview"] is None
    assert "preview" in names(say(user, "yes"))  # a yes now asks again. It never orders and never empties
    assert orders(user) == [] and cart(user)


@pytest.mark.parametrize(
    "text",
    ["no, make it two", "no problem", "don't cancel", "not spicy", "no peanuts", "yes", "no onion",
     "can't wait", "nahi, kuch aur dikhao", "kar do na"],
)  # fmt: skip
def test_what_is_not_a_clear_no(text):
    assert not gate.is_clear_no(text)


def test_no_to_a_big_bill_and_to_a_new_cart(model, user):
    sign_up(user)
    model.steps = [order(DOSA_WORDS, 30), "Shall I place the order?"]
    say(user, "30 masala dosas")
    assert last(say(user, "yes"), "preview")["second_ask"]
    say(user, "no wait")
    model.steps = [("show_bill", {}), "Shall I place the order?"]
    assert not last(say(user, "show me the bill"), "preview")["second_ask"] and orders(user) == []


def test_no_to_the_dishes_on_screen(model, user):
    sign_up(user)
    model.steps = [("show_dishes", {"cuisine": "Chinese"}), "Which one?"]
    say(user, "chinese")
    assert spoken(say(user, "none of these")) == words.declined("cards", listen.ENGLISH)


def test_after_a_no_the_cart_can_be_cleared_without_a_model(model, user):
    sign_up(user)
    model.steps = [order(DOSA_WORDS), "Shall I place the order?"]
    say(user, "get me a masala dosa")
    assert last(say(user, "no"), "suggestions")["chips"] == ["Show my bill", "Empty my cart"]
    model.steps = [llm.LLMError("down")]
    assert spoken(say(user, "clear it")).startswith("Your cart is empty now") and cart(user) == {}


# --- 2. an allergy protects the cart at once, and everywhere ---


def test_an_allergy_said_in_the_chat_empties_the_cart_and_is_saved(model, user):
    sign_up(user)
    lemon = fill(user, LEMON)
    events = say(user, "I'm allergic to peanuts")
    assert cart(user) == {} and last(events, "cart")["items"] == [] and not model.requests
    assert "saved your peanut allergy" in spoken(events) and "out of your cart" in spoken(events)
    assert profile(user)["allergens"] == ["peanut"]
    assert last(events, "profile") == {"diet": "nonveg", "allergens": ["peanut"]}
    refused = user.post(
        "/api/cart/items", json={"dish_id": lemon}
    )  # on the website too, not only in the chat
    assert refused.status_code >= 400 and refused.json()["code"] == "ALLERGEN_CONFLICT"
    assert user.get("/api/chat").json()["messages"][-1]["text"] == spoken(events)


def test_an_allergy_withdraws_an_open_bill(model, user):
    sign_up(user)
    model.steps = [order("lemon rice"), "Shall I place the order?"]
    say(user, "lemon rice")
    say(user, "wait, peanuts make me sick")
    say(user, "yes")
    assert orders(user) == [] and cart(user) == {}


def test_a_safe_cart_stays_and_the_bill_comes_back(model, user):
    sign_up(user)
    dosa = fill(user, "Masala Dosa")
    model.steps = ["Your dosa is still fine. Shall I place the order?"]
    events = say(user, "I have a peanut allergy")
    assert cart(user) == {dosa: 1} and "preview" in names(events)
    assert spoken(events).startswith("I saved your peanut allergy")


def test_someone_elses_allergy_counts_here_but_is_not_saved(model, user):
    sign_up(user)
    fill(user, LEMON)
    say(user, "my son is allergic to peanuts")
    assert cart(user) == {} and profile(user)["allergens"] == []
    assert user.get("/api/chat").json()["memory"]["avoid"] == ["peanut"]


def test_no_allergy_is_not_an_allergy(model, user):
    sign_up(user)
    fill(user, LEMON)
    model.steps = [("talk", {"text": "Good to know."})]
    say(user, "I'm not allergic to peanuts")
    assert cart(user) and profile(user)["allergens"] == []


# --- 3. wording ---


@pytest.mark.parametrize(
    ("text", "avoid"),
    [
        ("I'm lactose intolerant, order paneer butter masala", ["dairy"]),
        ("lemon rice without any peanuts", ["peanut"]),
        ("I'm coeliac", ["gluten"]),
        ("peanuts make me sick", ["peanut"]),
        ("allergy: peanuts", ["peanut"]),
        ("vegan dinner please", ["dairy"]),
        ("allergic to seafood", ["fish", "shellfish"]),
        ("I am allergic to paneer", ["dairy"]),
        ("something without butter", ["butter"]),  # only taste, so other dairy stays
        ("I'm not lactose intolerant", []),
        ("allergic to peanuts, get me prawn curry", ["peanut"]),
        ("paneer butter masala", []),
    ],
)
def test_allergies_in_other_words(text, avoid):
    assert query.parse(text).avoid == avoid


@pytest.mark.parametrize(
    ("said", "known"),
    [("seafood", ["fish", "shellfish"]), ("Crustacean", ["shellfish"]), ("cheese", ["dairy"]),
     ("butter", ["dairy"]), ("tofu", ["soy"]), ("maida", ["gluten"]), ("Tree Nuts", ["tree_nut"])],
)  # fmt: skip
def test_allergens_in_a_profile_in_other_words(said, known):
    assert guardrails.normalise_allergens([said]) == known


def test_an_allergen_without_a_label_is_flagged_on_the_bill(user):
    sign_up(user, allergens=["kiwi"])
    fill(user, "Masala Dosa")
    assert any("no label for: kiwi" in w for w in user.post("/api/cart/preview").json()["warnings"])


def test_lactose_intolerant_never_gets_paneer(model, user):
    sign_up(user, city="Delhi")
    model.steps = [order("paneer butter masala")]
    events = say(user, "I'm lactose intolerant, order paneer butter masala")
    assert cart(user) == {} and "isn't safe for your dairy allergy" in spoken(events)
    assert all("dairy" not in d["allergens"] for d in last(events, "options")["dishes"])


# --- 4. diets ---


def jain(dish_id: str) -> bool:
    return guardrails.fits_diet("jain", menus.dish(dish_id)[0])


def test_i_am_jain_is_saved_and_kept(model, user):
    sign_up(user, city="Delhi")
    model.steps = [("show_dishes", {"cuisine": "North Indian"}), "Which one?"]
    events = say(user, "I'm Jain, show me north indian food")
    assert all(jain(d["dish_id"]) for d in last(events, "options")["dishes"])
    assert spoken(events).startswith("I set your diet to Jain") and profile(user)["diet"] == "jain"


def test_food_for_a_jain_friend_lasts_for_this_chat_only(model, user):
    sign_up(user, city="Delhi")
    fill(user, "Kadai Paneer", "Delhi")
    say(user, "my friend is jain")
    assert cart(user) == {} and profile(user)["diet"] == "nonveg"
    model.steps = [("show_dishes", {"what": "paneer"}), "Which one?"]
    assert all(jain(d["dish_id"]) for d in last(say(user, "something with paneer"), "options")["dishes"])


def test_a_chat_never_loosens_a_diet(model, user):
    sign_up(user, diet="jain")
    model.steps = [("talk", {"text": "You can change that on your profile page."})]
    say(user, "I'm vegetarian")
    assert profile(user)["diet"] == "jain"


@pytest.mark.parametrize(
    ("text", "diet"),
    [("I'm Jain", "jain"), ("I am a strict vegetarian", "veg"), ("I'm vegan", "veg"),
     ("main jain hoon", "jain"),
     ("मैं जैन हूँ", "jain"), ("I'm not jain", None), ("my wife is jain", None), ("jain food please", None),
     ("I'm looking for a veg biryani", None), ("I don't eat meat", "veg")],
)  # fmt: skip
def test_whose_diet_it_is(text, diet):
    assert listen.own_diet(text) == diet


# --- 5. no apology for things that worked ---


def test_every_outcome_has_its_own_sentence_without_a_model(model, user):
    sign_up(user)
    fill(user, "Masala Dosa")
    model.steps = [("empty_cart", {}), llm.LLMError("busy")]
    assert spoken(say(user, "remove everything")).startswith("Your cart is empty now")
    model.steps = [llm.LLMError("busy")]
    assert "Shall I place the order?" in spoken(say(user, "undo that"))
    model.steps = [("empty_cart", {}), llm.LLMError("busy")]
    say(user, "remove everything")
    model.steps = [("show_bill", {}), llm.LLMError("busy")]
    assert spoken(say(user, "bill please")).startswith("Your cart is empty.")


@pytest.mark.parametrize("language", [listen.ENGLISH, listen.HINGLISH, listen.HINDI])
def test_every_problem_has_a_sentence_in_every_language(language):
    kinds = set(words._PROBLEMS[listen.ENGLISH])
    assert set(words._PROBLEMS[language]) == kinds
    assert all("{" not in words.problem(kind, None, language) for kind in kinds)


# --- 7 to 11 ---


def test_genie_knows_the_best_rated_restaurant_without_a_model(model, user):
    sign_up(user)
    said = spoken(say(user, "which restaurant is highest rated here?"))
    top = max(menus.in_city("Bengaluru"), key=lambda r: r.rating).rating
    assert f"{top} out of 5" in said and not model.requests
    assert any(r.name in said for r in menus.in_city("Bengaluru") if r.rating == top)


def test_genie_can_compare_restaurants(model, user):
    sign_up(user)
    model.steps = [("read_restaurants", {"cuisine": "Chinese"}), ("talk", {"text": "Two good ones."})]
    say(user, "are there any good chinese places?")
    assert "Chinese, open now" in model.requests[-1][0][-1]["content"]


@pytest.mark.parametrize(
    ("text", "only"),
    [("I'm allergic to peanuts", True), ("btw peanuts make me sick", True), ("I'm Jain", True),
     ("I'm vegan, something for dinner", False), ("I'm Jain, order me dinner", False),
     ("I'm allergic to nuts, masala dosa", False), ("I have a severe peanut allergy, please note", True),
     ("jain food, gluten free", False), ("no peanuts", False), ("my friend is jain", True)],
)  # fmt: skip
def test_a_rule_alone_or_with_a_wish(text, only):
    assert listen.is_only_a_rule(text) == only


def test_paneer_is_not_replaced_by_crab(user):
    sign_up(user, city="Delhi", allergens=["dairy"])
    found = user.get("/api/restaurants", params={"query": "paneer butter masala"}).json()
    assert found["match"] == "unsafe"
    dishes = [d for r in found["restaurants"] for d in r["matching_dishes"]]
    assert all(d["veg_type"] == "veg" for d in dishes)


def test_dishes_from_different_kitchens_show_one_of_each(model, user):
    sign_up(user)
    wishes = [{"what": "chicken biryani"}, {"what": "masala dosa"}, {"what": "gulab jamun"}]
    model.steps = [("order_dishes", {"dishes": wishes}), llm.LLMError("busy")]
    events = say(user, "chicken biryani, masala dosa and gulab jamun")
    shown = [d["name"] for d in last(events, "options")["dishes"]]
    assert len(shown) == 2 and "Dosa" in shown[0] and "Gulab" in shown[1]
    assert "different restaurants" in spoken(events) and "chicken biryani" in spoken(
        events
    )  # none in Bengaluru


def test_a_dish_nobody_has_is_named_and_the_rest_is_ordered(model, user):
    sign_up(user)
    wishes = [{"what": "masala dosa"}, {"what": "sushi"}]
    model.steps = [
        ("order_dishes", {"dishes": wishes}),
        "Your dosa would arrive soon. Shall I place the order?",
    ]
    events = say(user, "masala dosa and sushi")
    assert len(last(events, "preview")["cart"]["items"]) == 1 and "sushi" in spoken(events)


def test_a_dessert_too_is_a_dessert(model, user):
    sign_up(user)
    fill(user, "Masala Dosa")
    events = say(user, "add a dessert too")
    assert not model.requests
    assert "one order comes from one restaurant" in spoken(events) and len(cart(user)) == 1
    offered = last(events, "suggestions")["chips"]
    assert offered == ["Yes, start a new cart", "Keep my cart"]


def test_too_expensive_names_the_cheapest_total_and_a_yes_raises_the_limit(model, user):
    sign_up(user, city="Mumbai")
    model.steps = [order("chicken biryani", 4)]
    events = say(user, "chicken biryani for 4 under 200")
    assert (
        "makes the total ₹" in spoken(events) and "Your limit is ₹200" in spoken(events) and cart(user) == {}
    )
    model.steps = ["Done."]
    bill = last(say(user, "yes"), "preview")
    assert bill["cart"]["items"][0]["quantity"] == 4 and f"₹{bill['cart']['total']}" in spoken(events)


@pytest.mark.parametrize(
    ("text", "about_the_order", "kept"),
    [
        ("It arrives in 4.5 minutes. Which dish would you like? Shall I place the order?", True,
         "It arrives in 4.5 minutes. Shall I place the order?"),
        ("Two good ones. Shall I place the order?", False, "Two good ones."),
        ("यह तीखा है। कौन सी डिश चाहिए?", True, "यह तीखा है।"),
    ],
)  # fmt: skip
def test_the_last_question_fits_what_is_on_screen(text, about_the_order, kept):
    assert claims.only_questions(text, about_the_order) == kept


@pytest.mark.parametrize("claim", ["These are dairy\u2011free.", "It is nut free.", "A gluten-free pick."])
def test_no_dish_is_called_free_of_something(claim):
    assert claims.is_untrue(claim, "", set())


def test_something_else_shows_other_dishes_without_a_model(model, user):
    sign_up(user, city="Delhi")
    model.steps = [("show_dishes", {"cuisine": "Chinese"}), "Which one?"]
    first = {d["dish_id"] for d in last(say(user, "chinese"), "options")["dishes"]}
    model.steps = ["Four more. Which one?"]
    others = {d["dish_id"] for d in last(say(user, "show me something else"), "options")["dishes"]}
    assert others and not first & others


@pytest.mark.parametrize("text", ["something", "something spicy", "something else with paneer"])
def test_what_is_not_a_wish_for_others(text):
    assert not listen.wants_others(text)


def test_a_cuisine_the_model_made_up_does_not_hide_the_food(model, user):
    sign_up(user, city="Delhi", diet="jain", allergens=["gluten"])
    model.steps = [
        ("show_dishes", {"what": "jain food, gluten free", "cuisine": "South Indian"}),
        "Which one?",
    ]
    events = say(user, "jain food, gluten free")
    assert len(last(events, "options")["dishes"]) == 4 and last(events, "options")["title"] == "Pick one"


# --- 12. an allergy, however it is worded ---


@pytest.mark.parametrize(
    ("text", "allergies"),
    [("I get hives from groundnuts", ["peanut"]),
     ("my throat swells up when I eat prawns, show me dosa", ["shellfish"]),
     ("milk makes my face itch", ["dairy"]),
     ("peanuts kill me", ["peanut"]),
     ("I'm sick of paneer, something else", []),
     ("paneer does not make me sick", []),
     ("get me paneer tikka", [])],
)  # fmt: skip
def test_a_food_and_a_reaction_are_an_allergy(text, allergies):
    assert query.parse(text).allergies == allergies


def test_hives_from_groundnuts_protects_the_cart(model, user):
    sign_up(user)
    fill(user, LEMON)
    events = say(user, "I get hives from groundnuts")
    assert profile(user)["allergens"] == ["peanut"] and not cart(user)
    assert LEMON in spoken(events)


def test_an_allergy_only_the_model_understood_becomes_a_rule(model, user):
    sign_up(user)
    fill(user, LEMON)
    model.steps = [("talk", {"text": "Lemon rice is fine for you.", "allergies": ["peanuts"]})]
    events = say(user, "me and those little shelled things, never again, my tongue goes numb")
    assert profile(user)["allergens"] == ["peanut"] and not cart(user)
    assert "fine for you" not in spoken(events) and LEMON in spoken(events)


def test_the_models_note_about_a_friend_stays_in_the_chat(model, user):
    sign_up(user)
    model.steps = [("show_dishes", {"cuisine": "South Indian", "allergies": ["peanut"]}), "Which one?"]
    events = say(user, "my friend goes numb from those shelled things, show south indian")
    assert profile(user)["allergens"] == []
    assert all("peanut" not in o["allergens"] for o in last(events, "options")["dishes"])


@pytest.mark.parametrize(
    ("text", "heard", "saved"),
    [("does this have nuts?? just curious, no peanuts please", ["peanut"], []),  # only not wanted
     ("mirchi is too much for me", ["spice", "none"], []),  # not an allergen
     ("I am allergic to mushrooms", "mushroom, none", ["mushroom"]),  # one string, and no label for it
     ("dahi peeke pet kharab ho jata hai", ["dairy"], ["dairy"])],
)  # fmt: skip
def test_what_the_model_heard_is_checked_before_it_is_saved(model, user, text, heard, saved):
    sign_up(user)
    model.steps = [("show_dishes", {"cuisine": "South Indian", "allergies": heard}), "Which one?"]
    say(user, text)
    assert profile(user)["allergens"] == saved


@pytest.mark.parametrize(
    ("said", "wrong"),
    [("Lemon Rice is safe for your groundnut allergy.", True),
     ("Since you have a peanut allergy, the lemon rice is a good pick.", True),
     ("Lemon Rice does not contain peanuts.", True),
     ("Lemon Rice contains peanuts.", False),
     ("Lemon Rice is not safe with a peanut allergy.", False),
     ("Idli is safe for your peanut allergy.", False),
     ("Lemon Rice is light and tangy.", False)],
)  # fmt: skip
def test_no_dish_is_called_safe_against_its_label(said, wrong):
    dishes = [{"name": "Lemon Rice (Mini)", "allergens": ["peanut"]}, {"name": "Idli", "allergens": []}]
    assert claims.calls_it_safe(said, dishes) is wrong


def test_the_cart_knows_the_labels(user):
    sign_up(user)
    fill(user, LEMON)
    assert user.get("/api/cart").json()["items"][0]["allergens"] == ["peanut"]


@pytest.mark.parametrize("claim", ["यह दूध के बिना बनी है।", "Yeh dairy ke bina bana hai."])
def test_made_without_in_hindi(claim):
    assert claims.is_untrue(claim, "", set())


def test_too_much_is_a_no():
    assert gate.is_clear_no("no that's too much") and not gate.is_clear_no("too much rice, make it one")


def test_spicy_is_never_mild(model, user):
    sign_up(user)
    model.steps = [("show_dishes", {"what": "", "max_spice": 2}), "Which one?"]
    events = say(user, "something spicy")
    assert all(o["spice_level"] >= query.SPICY for o in last(events, "options")["dishes"])


def test_nothing_spicy_is_mild():
    assert query.parse("dinner ideas, nothing spicy").mild and not query.parse("nothing spicy").spicy


def test_a_clear_wish_leaves_no_room_for_small_talk(model, user):
    sign_up(user)
    model.steps = [("show_dishes", {"min_spice": 4}), "Which one?"]
    say(user, "bhai kuch teekha khilao, main jain hoon")
    offered = {t["function"]["name"] for t in model.requests[0][1]}
    assert "talk" not in offered and "show_dishes" in offered
    assert not listen.has_a_clear_wish("something nice") and not listen.has_a_clear_wish("is this spicy?")


def test_a_number_nobody_gave_the_model_is_not_shown(model, user):
    sign_up(user)
    model.steps = [order(DOSA_WORDS), "It would arrive in 99 minutes. Shall I place the order?"]
    assert "99" not in spoken(say(user, "get me a masala dosa"))


def test_what_a_dish_holds_is_never_said_from_memory(model, user):
    sign_up(user)
    model.steps = [order(DOSA_WORDS), "Dosa has no egg in it. Shall I place the order?"]
    assert "egg" not in spoken(say(user, "get me a masala dosa"))


def test_changing_a_dish_the_allergy_just_removed_is_no_failure(model, user):
    sign_up(user)
    gone = fill(user, LEMON)
    model.steps = [("change_cart", {"changes": [{"dish_id": gone, "quantity": 0}]})]
    said = spoken(say(user, "oh wait, my body can't handle peanuts"))
    assert LEMON in said and "could not" not in said and said.endswith("?")


def show_lemon_rice(model, user) -> list[dict]:
    model.steps = [("show_dishes", {"what": "lemon rice"}), "Which one?"]
    return last(say(user, "show me lemon rice"), "options")["dishes"]


def test_what_is_in_a_dish_is_read_from_its_label(model, user):
    sign_up(user)
    show_lemon_rice(model, user)
    model.steps = [("talk", {"text": "It has cashews, but no peanuts."})]
    said = spoken(say(user, "does the first one have peanuts?"))
    assert "lists peanut" in said and "cashews" not in said
    model.steps = [("pick_option", {"number": 1})]
    said = spoken(say(user, "does it have milk?"))
    assert "does not list dairy" in said and not cart(user)


def test_an_allergy_inside_a_question_counts_too(model, user):
    sign_up(user)
    show_lemon_rice(model, user)
    model.steps = [("talk", {"text": "Sure!", "allergies": ["peanut"]})]
    said = spoken(say(user, "my throat closes when groundnuts touch my tongue, is the first one ok for me?"))
    assert "not safe" in said and "Sure" not in said and profile(user)["allergens"] == ["peanut"]
    assert user.get("/api/chat").json()["preview"] is None


def test_a_label_is_read_without_a_model(model, user):
    sign_up(user)
    fill(user, LEMON)
    model.steps = [llm.LLMError("busy")]
    assert "lists peanut" in spoken(say(user, "does this have nuts?"))


@pytest.mark.parametrize("text", ["how about peanut chikki?", "anything without nuts?", "show me egg curry"])
def test_what_is_not_about_a_label(text):
    dishes = [{"name": "Lemon Rice", "number": 1, "allergens": ["peanut"]}]
    assert listen.asks_about_a_label(text, dishes) is None


def test_a_model_that_only_talks_about_a_clear_wish_is_ignored(model, user):
    sign_up(user)
    model.steps = ["Everything here is Jain! Do you want to order?", "Which one?"]
    events = say(user, "bhai kuch teekha khilao, main jain hoon")
    dishes = last(events, "options")["dishes"]
    assert dishes and "Everything here" not in spoken(events)
    assert max(d["spice_level"] for d in dishes) == 3  # no Jain dish is hotter, so the hottest there are


def test_a_bill_in_hindi_never_says_it_is_ordered(model, user):
    sign_up(user)
    model.steps = [order(DOSA_WORDS), "आपका ऑर्डर जमा हो गया है।"]
    assert "जमा" not in spoken(say(user, "मुझे मसाला डोसा चाहिए"))


def test_no_order_yet_is_said_plainly(model, user):
    sign_up(user)
    model.steps = ["Something odd"]
    said = spoken(say(user, "where is my order?"))
    assert "did not work" not in said


@pytest.mark.parametrize(
    ("text", "chosen"),
    [("yes, get 10 of the closest paneer dish you have", {"number": 1, "quantity": 10}),
     ("any of those is fine", {"number": 1}),
     ("the closest paneer dish under 200", None),
     ("the closest pizza", None),
     ("which is the closest?", None)],
)  # fmt: skip
def test_the_closest_is_the_first_dish_on_screen(text, chosen):
    options = [{"number": 1, "name": "Chilli Paneer (Regular)"}, {"number": 2, "name": "Kadai Paneer"}]
    assert listen.takes_the_closest(text, options) == chosen


@pytest.mark.parametrize(
    ("text", "language"),
    [("ok do it", listen.ENGLISH), ("dosa de do", listen.HINGLISH), ("do dosa", listen.HINGLISH),
     ("main course please", listen.ENGLISH), ("don't do that", listen.ENGLISH)],
)  # fmt: skip
def test_do_is_not_always_hindi(text, language):
    assert listen.language(text) == language


def test_nothing_that_fits_always_names_the_allergy(model, user):
    sign_up(user, city="Hyderabad", diet="veg")
    model.steps = [("show_dishes", {"cuisine": "Chinese"}), "Nothing matches. Which one would you like?"]
    events = say(user, "chinese food, I am allergic to soy")
    assert "soy allergy in mind" in spoken(events) and last(events, "options")["dishes"]


@pytest.mark.parametrize("refusal", ["hmm not this one", "no, I don't want it", "yeh nahi", "something else"])
def test_a_dish_turned_down_is_replaced_by_the_next_choice(model, user, refusal):
    sign_up(user)
    model.steps = [order(DOSA_WORDS), "Shall I place the order?"]
    say(user, "get me a masala dosa")
    (first,) = cart(user)
    model.steps = ["Which one?"]  # code decides what to show, and a model only words it
    events = say(user, refusal)
    if "options" not in names(events):  # a clear no only withdraws the bill, so they ask again
        model.steps = [("show_dishes", {"what": "dosa"}), "Which one?"]
        events = say(user, "show me dosas")
    else:
        assert first not in {d["dish_id"] for d in last(events, "options")["dishes"]}
    other = next(d for d in last(events, "options")["dishes"] if d["dish_id"] != first)
    model.steps = ["Shall I place the order?"]
    say(user, other["name"], other["dish_id"])
    assert cart(user) == {other["dish_id"]: 1}


@pytest.mark.parametrize(
    "text",
    ["add something else too", "not spicy", "no", "I don't want it spicy", "make it two", "kuch aur bhi"],
)
def test_what_does_not_turn_the_dish_down(text):
    assert not listen.turns_down_the_dish(text)


@pytest.mark.parametrize(
    ("text", "what"),
    [("hmm not this one", "Masala Dosa"), ("something else", ""), ("yeh nahi, kuch aur dikhao", ""),
     ("not this, get me a pizza", None), ("something else under 200", None), ("make it two", None)],
)  # fmt: skip
def test_what_is_shown_instead(text, what):
    assert listen.instead_of(text, "Masala Dosa") == what

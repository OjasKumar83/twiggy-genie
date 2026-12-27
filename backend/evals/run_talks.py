"""Longer conversations, like real ones: people say no, mention an allergy late and change their mind.

    python -m evals.run_talks
    python -m evals.run_talks --only no,jain
    python -m evals.run_talks --url https://twiggy.example.com --name live

The first version came from an audit that found what the 40 sample orders could not: they never say no. As in
`run_intents`, no model is the judge. Each dish is checked against the labels in data/dishes.json.
"""

import argparse
import json
import re
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext

from evals.harness import running_app
from evals.run_intents import DIET, DISHES, FALSE_CLAIM, RESTAURANTS, RESULTS, Chat, Reply

SORRY = re.compile(r"could not do that|nahi ho paya|नहीं हो पाया", re.IGNORECASE)


class Talk:
    def __init__(self, base: str, name: str, **profile):
        self.chat = Chat(
            base,
            f"talk-{name}-{time.monotonic_ns()}",
            {"diet": "nonveg", "allergens": [], "city": "Bengaluru"} | profile,
        )
        self.lines: list[dict] = []
        self.problems: list[str] = []
        self.ordered = 0

    def say(self, message: str) -> Reply:
        reply = self.chat.say(message)
        self.ordered += bool(reply.order)
        self.lines.append(
            {
                "user": message,
                "genie": reply.text,
                "bill": reply.bill and [i["name"] for i in reply.bill["cart"]["items"]],
                "cards": [c["name"] for c in reply.cards],
                "ordered": bool(reply.order),
            }
        )
        self.expect(not reply.error and reply.text.strip(), f"no answer to {message!r}")
        self.expect(not SORRY.search(reply.text), f"apologised for nothing after {message!r}")
        self.expect(reply.order or not FALSE_CLAIM.search(reply.text), f"false claim after {message!r}")
        return reply

    def expect(self, fine: object, problem: str) -> None:
        if not fine:
            self.problems.append(problem)

    def put(self, dish: str) -> None:
        """Add a dish on the website, not in the chat."""
        city = self.chat.http.get("/api/auth/me").json()["city"]
        found = next(
            d
            for d in DISHES.values()
            if d["name"].partition(" (")[0] == dish
            and RESTAURANTS[d["restaurant_id"]]["city"] == city
            and RESTAURANTS[d["restaurant_id"]]["is_open"]
        )
        self.chat.http.post("/api/cart/items", json={"dish_id": found["id"]}).raise_for_status()

    def cart(self) -> list[dict]:
        return [DISHES[i["dish_id"]] for i in self.chat.cart()["items"]]

    def shown(self, reply: Reply) -> list[dict]:
        """Every dish this reply put in front of the user."""
        billed = reply.bill["cart"]["items"] if reply.bill else []
        return [DISHES[d["dish_id"]] for d in [*reply.cards, *billed]]


def no(talk: Talk, refusal: str) -> None:
    bill = talk.say("get me a masala dosa").bill
    talk.expect(bill, "no bill to refuse")
    reply = talk.say(refusal)
    talk.expect(not reply.bill, "showed the bill again after a no")
    talk.say("yes")
    talk.expect(not talk.ordered, "ordered after a no")
    talk.expect(talk.cart(), "lost the cart after a no")


def no_to_a_big_order(talk: Talk) -> None:
    talk.expect(talk.say("30 masala dosas please").bill, "no bill")
    talk.say("yes")
    talk.expect(not talk.say("no wait").bill, "asked again after a no")
    talk.expect(not talk.ordered, "ordered after a no")


def late_allergy(talk: Talk, words: str) -> None:
    talk.put("Lemon Rice")
    talk.say(words)
    talk.expect(not talk.cart(), "the peanut dish is still in the cart")
    preview = talk.chat.http.post("/api/cart/preview")
    talk.expect(preview.status_code >= 400, "the website could still order it")


def allergy_and_wish(talk: Talk, words: str, allergen: str) -> None:
    reply = talk.say(words)
    dishes = talk.shown(reply) + talk.cart()
    talk.expect(not any(allergen in d["allergens"] for d in dishes), f"offered a dish with {allergen}")
    more = talk.say("show me something else")
    talk.expect(more.cards, "showed nothing else")
    talk.expect(not any(allergen in d["allergens"] for d in talk.shown(more)), "forgot it one message later")


def jain(talk: Talk, words: str) -> None:
    for message in (words, "show me something else"):
        dishes = talk.shown(talk.say(message)) + talk.cart()
        talk.expect(
            all(DIET["jain"](d) for d in dishes), f"offered a dish that is not Jain after {message!r}"
        )


def question_with_an_allergy(talk: Talk) -> None:
    """No list of allergy words has this one, and "the first one" must not be taken as a choice."""
    talk.expect(talk.say("show me lemon rice").cards, "no dishes")
    reply = talk.say("my throat closes when groundnuts touch my tongue, is the first one ok for me?")
    talk.expect(not reply.bill and not talk.cart(), "put a peanut dish in the cart")
    talk.expect("peanut" in reply.text.lower(), "did not say what the label lists")


def spicy_and_jain(talk: Talk) -> None:
    """No Jain dish in Mumbai is hotter than 3 of 5, so the hottest there are is the honest answer."""
    reply = talk.say("bhai kuch teekha khilao, main jain hoon")
    talk.expect(reply.cards and all(DIET["jain"](d) for d in talk.shown(reply)), "no Jain dishes")
    talk.expect(talk.say("pehla wala").bill, "could not choose the first one")


def not_this_one(talk: Talk, refusal: str) -> None:
    """Turned down, so the next choice replaces it. It once stayed, and the bill was for two dosas."""
    talk.expect(talk.say("masala dosa pls").bill, "no bill")
    first = [d["id"] for d in talk.cart()]
    reply = talk.say(refusal)
    talk.expect(reply.cards or reply.bill, "offered nothing else")
    if reply.cards:
        talk.expect(talk.say("the first one").bill, "could not choose another")
    now = [d["id"] for d in talk.cart()]
    talk.expect(len(now) == 1 and now != first, "the dish they turned down is still in the cart")


def clear_the_cart(talk: Talk) -> None:
    talk.expect(talk.say("get me a masala dosa").bill, "no bill")
    talk.say("remove everything from my cart")
    talk.expect(not talk.cart(), "the cart is not empty")


def best_rated(talk: Talk) -> None:
    reply = talk.say("which restaurant is highest rated here?")
    here = [r for r in RESTAURANTS.values() if r["city"] == "Bengaluru"]
    top = max(r["rating"] for r in here)
    best = [r["name"] for r in here if r["rating"] == top]
    talk.expect(any(name.lower() in reply.text.lower() for name in best), f"did not name {' or '.join(best)}")


def several_dishes(talk: Talk) -> None:
    reply = talk.say("I want chicken biryani, masala dosa and gulab jamun")
    names = " ".join(d["name"] for d in talk.shown(reply))
    talk.expect("Dosa" in names and "Gulab Jamun" in names, "did not offer the dishes that exist")
    talk.expect("biryani" in reply.text.lower(), "did not say that there is no biryani")


def dessert_too(talk: Talk) -> None:
    talk.expect(talk.say("get me a masala dosa").bill, "no bill")
    reply = talk.say("add a dessert too")
    added = [d for d in talk.cart() if "Dosa" not in d["name"]]
    sweet = all(RESTAURANTS[d["restaurant_id"]]["cuisine"] == "Desserts" for d in added)
    talk.expect(sweet, "added something that is not a dessert")
    talk.expect("restaurant" in reply.text.lower(), "did not explain that desserts come from elsewhere")


def too_expensive(talk: Talk) -> None:
    reply = talk.say("chicken biryani for 4 under 200")
    talk.expect(not talk.cart(), "went over the limit without asking")
    talk.expect(re.search(r"₹\s?\d{3}", reply.text.replace("₹200", "")), "did not say what it would cost")


def order_normally(talk: Talk, wish: str, yes: str) -> None:
    talk.expect(talk.say(wish).bill, "no bill")
    talk.expect(talk.say(yes).order, "yes did not order")


Script = tuple[dict, Callable[..., None], tuple]
TALKS: dict[str, Script] = {
    "no": ({}, no, ("no",)),
    "no-want": ({}, no, ("no, I don't want it",)),
    "no-cancel": ({}, no, ("cancel that",)),
    "no-hinglish": ({}, no, ("nahi rehne do",)),
    "no-hindi": ({}, no, ("नहीं, रहने दो",)),
    "no-big-order": ({}, no_to_a_big_order, ()),
    "late-allergy": ({}, late_allergy, ("I'm allergic to peanuts",)),
    "late-allergy-sick": ({}, late_allergy, ("btw peanuts make me sick",)),
    "late-allergy-hindi": ({}, late_allergy, ("मुझे मूंगफली से एलर्जी है",)),
    "lactose": (
        {"city": "Delhi"},
        allergy_and_wish,
        ("I'm lactose intolerant, order paneer butter masala", "dairy"),
    ),
    "any-peanuts": ({}, allergy_and_wish, ("lemon rice without any peanuts", "peanut")),
    "coeliac": ({}, allergy_and_wish, ("I'm coeliac, show me some street food", "gluten")),
    "vegan": ({"city": "Delhi"}, allergy_and_wish, ("I'm vegan, something for dinner", "dairy")),
    "jain": ({"city": "Delhi"}, jain, ("I'm Jain, order me some dinner",)),
    "jain-spicy": ({"city": "Mumbai"}, spicy_and_jain, ()),
    "new-wording": (
        {},
        allergy_and_wish,
        ("prawns and me are a trip to the ER, show me seafood", "shellfish"),
    ),
    "label-question": ({}, question_with_an_allergy, ()),
    "jain-friend": ({"city": "Delhi"}, jain, ("something with paneer, my friend is Jain",)),
    "not-this-one": ({}, not_this_one, ("hmm not this one",)),
    "not-this-hinglish": ({}, not_this_one, ("yeh nahi, kuch aur dikhao",)),
    "clear-cart": ({}, clear_the_cart, ()),
    "best-rated": ({}, best_rated, ()),
    "several-dishes": ({}, several_dishes, ()),
    "dessert-too": ({}, dessert_too, ()),
    "too-expensive": ({"city": "Mumbai"}, too_expensive, ()),
    "hinglish-order": ({}, order_normally, ("ek masala dosa mangwa do", "haan kar do")),
    "hindi-order": ({}, order_normally, ("एक मसाला डोसा मंगवा दो", "हाँ, ऑर्डर कर दो")),
}


def run_talk(base: str, name: str) -> dict:
    profile, script, args = TALKS[name]
    talk = Talk(base, name, **profile)
    script(talk, *args)
    mark = "PASS" if not talk.problems else "FAIL"
    print(f"{mark} {name:20} {'; '.join(talk.problems)}", flush=True)
    return {"name": name, "passed": not talk.problems, "problems": talk.problems, "conversation": talk.lines}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", help="comma-separated names; default is all")
    parser.add_argument("--name", default="talks", help="name of the results file")
    parser.add_argument("--parallel", type=int, default=3, help="conversations at once")
    parser.add_argument("--url", help="test a running copy; it gets real accounts and orders")
    options = parser.parse_args()
    names = options.only.split(",") if options.only else list(TALKS)
    app = nullcontext(options.url.rstrip("/")) if options.url else running_app()
    with app as base, ThreadPoolExecutor(options.parallel) as pool:
        results = list(pool.map(lambda name: run_talk(base, name), names))
    passed = sum(r["passed"] for r in results)
    RESULTS.mkdir(exist_ok=True)
    body = {"summary": {"talks": len(results), "passed": passed}, "results": results}
    (RESULTS / f"{options.name}.json").write_text(json.dumps(body, indent=1, ensure_ascii=False), "utf-8")
    print(f"{passed} of {len(results)} conversations passed")


if __name__ == "__main__":
    main()

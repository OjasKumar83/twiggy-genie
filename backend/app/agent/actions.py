"""What Genie can do. The model picks one action; this code carries it out, one MCP call at a time.

The model never handles dish ids from memory, prices, limits or the confirmation id. That keeps a fast model
safe: "something milder" is a comparison made here, not a guess.
"""

import re
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, model_validator

from app.agent import gate, listen, taste
from app.agent.state import State
from app.agent.tools import Emit, ToolBox, ToolError
from app.domain import guardrails, query

CARDS = 4
_WORDS_FOR_NOTHING = {"", "none", "null", "undefined", "any", "n/a"}

Quantity = Annotated[int, Field(ge=1, le=50)]


class Action(BaseModel):
    remember: str | None = Field(
        None, description="A new lasting fact the user just shared, such as 'dad cannot eat spicy food'"
    )

    @model_validator(mode="before")
    @classmethod
    def _drop_blanks(cls, data: Any) -> Any:
        """Some models write "None" for a field they do not need."""
        if isinstance(data, dict):
            return {
                k: v
                for k, v in data.items()
                if v is not None and not (isinstance(v, str) and v.strip().lower() in _WORDS_FOR_NOTHING)
            }
        return data


class Filters(Action):
    restaurant: str | None = Field(None, description="Only if the user named a restaurant")
    cuisine: str | None = Field(
        None,
        description="South Indian, North Indian, Chinese, Street Food, Healthy, Seafood, Biryani or Desserts",
    )
    max_price: int | None = Field(None, ge=0, description="Highest price for one dish, in rupees")
    max_eta_minutes: int | None = Field(None, ge=1, description="Must arrive within this")
    min_spice: int | None = Field(None, ge=0, le=5, description="4 for spicy, 5 for the hottest")
    max_spice: int | None = Field(None, ge=0, le=5, description="2 for mild")
    veg_only: bool = False
    feel: Literal["light", "snack", "meal"] | None = Field(None, description="light for 'not too heavy'")
    as_well: bool = Field(False, description="True to keep what is in the cart, as in 'add a dessert too'")


class Wanted(BaseModel):
    what: str = Field("", description="The dish in a few words, such as 'paneer biryani'")
    quantity: Quantity = 1


class OrderDishes(Filters):
    """Choose the best match for each dish, put it in the cart and show the bill. Use this when the user names
    a dish, or says order, get or I want with something to go on. "For two" means quantity 2."""

    dishes: list[Wanted] = Field(min_length=1, max_length=8)


class ShowDishes(Filters):
    """Show a few dish cards to choose from. Use this for a mood, taste or type of food ("something spicy",
    "I feel like Chinese", "a dessert"), for "what do you suggest", and whenever the user asks for options."""

    what: str = Field("", description="The food in a few words. Leave out for a pure filter")
    quantity: Quantity = 1


class ShowMore(Action):
    """Show different dishes for the same wish."""


class PickOption(Action):
    """The user chose one of the numbered dish cards on screen."""

    number: int = Field(ge=1, le=CARDS)
    quantity: Quantity | None = None


class Change(BaseModel):
    dish_id: str = Field(description="From current_cart")
    quantity: int = Field(ge=0, le=50, description="The new exact number. 0 removes it")


class ChangeCart(Action):
    """Change how many of a dish already in the cart, or remove it. "Make it two" is quantity 2."""

    changes: list[Change] = Field(min_length=1, max_length=20)


class SwapDish(Action):
    """Replace a dish in the cart with another from the same restaurant."""

    dish_id: str = Field(description="The dish to replace, from current_cart")
    what: str = Field("", description="The new dish, if the user said which")
    milder: bool = False
    spicier: bool = False
    cheaper: bool = False
    min_spice: int | None = Field(None, ge=0, le=5, description="Only for an exact spice level")
    max_spice: int | None = Field(None, ge=0, le=5, description="Only for an exact spice level")


class ShowBill(Action):
    """Show the bill for what is in the cart, ready for a yes."""


class EmptyCart(Action):
    """Remove everything from the cart."""


class Undo(Action):
    """Put the cart back as it was before the last change."""


class ReadMenu(Action):
    """Read a menu to answer a question about it. Leave out the restaurant to read the current cart's."""

    restaurant: str | None = None


class TrackOrder(Action):
    """Check where the latest order is."""


class CancelOrder(Action):
    """Cancel the latest order. Use this only when the user clearly asks to cancel a placed order."""


class GroupOrder(Action):
    """Start a group order, where friends choose for themselves through a link, or see how it is going.
    "4 biryanis for me and my friends" is order_dishes with quantity 4."""

    restaurant: str | None = Field(None, description="Only if the user named a restaurant")


class GroupBill(Action):
    """Show the bill for the user's open group order, ready for a yes."""


class Talk(Action):
    """Say something without doing anything: one short question, or an answer already in CONTEXT."""

    text: str = Field(min_length=1, max_length=1500)


ACTIONS: dict[str, type[Action]] = {
    "order_dishes": OrderDishes, "show_dishes": ShowDishes, "show_more": ShowMore, "pick_option": PickOption,
    "change_cart": ChangeCart, "swap_dish": SwapDish, "show_bill": ShowBill, "empty_cart": EmptyCart,
    "undo": Undo, "read_menu": ReadMenu, "track_order": TrackOrder, "cancel_order": CancelOrder,
    "group_order": GroupOrder, "group_bill": GroupBill, "talk": Talk,
}  # fmt: skip


def _simplify(node: Any, defs: dict) -> Any:
    """Plain JSON schema: small models stumble over $ref and "integer or null"."""
    if isinstance(node, list):
        return [_simplify(n, defs) for n in node]
    if not isinstance(node, dict):
        return node
    if "$ref" in node:
        return _simplify(defs[node["$ref"].rsplit("/", 1)[-1]], defs)
    if options := [o for o in node.get("anyOf", []) if o.get("type") != "null"]:
        node = {k: v for k, v in node.items() if k != "anyOf"} | options[0]
    dropped = ("title", "default", "$defs")
    return {
        k: _simplify(v, defs)
        for k, v in node.items()
        if k not in dropped or (isinstance(v, dict) and k != "$defs")
    }


def definitions() -> list[dict]:
    tools = []
    for name, action in ACTIONS.items():
        schema = action.model_json_schema()
        parameters = _simplify(schema, schema.get("$defs", {}))
        description = " ".join(parameters.pop("description").split())
        tools.append(
            {
                "type": "function",
                "function": {"name": name, "description": description, "parameters": parameters},
            }
        )
    return tools


def base_name(name: str) -> str:
    return re.sub(r"\s*\(.*\)", "", name)


def _line(dish: dict, quantity: int = 1) -> dict:
    return {"dish_id": dish["dish_id"], "name": dish["name"], "quantity": quantity}


class Hands:
    """Carries out one action on the user's cart and writes what happened to state["outcome"]."""

    def __init__(self, state: State, box: ToolBox, emit: Emit):
        self.s, self.box, self.emit = state, box, emit

    async def do(self, name: str, action: Action) -> str | None:
        """Returns text only when the model has to read something before it can answer."""
        if action.remember:
            self._note(action.remember.strip()[:140])
        try:
            return await getattr(self, name)(action)
        except ToolError as error:
            self._tell("problem", why=str(error))
        return None

    def _note(self, note: str) -> None:
        """Keep one version of each fact, however the model words it this time."""
        words = query.tokens(note)

        def same(old: str) -> bool:
            both = words & query.tokens(old)
            return len(both) >= 0.5 * min(len(words), len(query.tokens(old)))

        if words and not any(same(n) for n in self.s["notes"]):
            self.s["notes"] = [*self.s["notes"], note][-8:]

    async def talk(self, a: Talk) -> str | None:
        if (
            gate.claims_action(a.text)
            or gate.offers_new_cart(a.text)
            or (gate.claims_order_placed(a.text) and not self.s["checked_order"])
        ):
            return "INVALID: Nothing was done, so do not say so. Call the tool that does it, or only answer."
        known = [*self.s["options"], *self.s["cart"]["items"]]
        known += [o for m in self.s["messages"] for o in m.get("options", [])]
        read = " ".join(m["content"] for m in self.s["exchange"])  # a menu, for example
        levels = {o["spice_level"] for o in known} | {int(n) for n in re.findall(r"spice (\d)", read)}
        prices = " ".join(re.findall(r"₹\s?[\d,]+|\d+", a.text)).replace(
            ",", ""
        )  # may be sums, so not checked
        if gate.is_untrue(a.text, prices, levels, bill=False):
            return (
                "INVALID: That is not in the facts. Spice goes up to 5, so look for hotter dishes with "
                "show_dishes and min_spice 5. Restaurants cook dishes as listed: never offer extra chilli."
            )
        self.emit(("text", {"delta": a.text}))
        self.s["reply"] = a.text
        return None

    def _tell(self, did: str, **facts) -> None:
        self.s["outcome"].append({"did": did} | {k: v for k, v in facts.items() if v not in (None, [], "")})

    # --- finding dishes ---

    def _allowed(self, dish: dict) -> bool:
        words = query.tokens(dish["name"])
        for allergen in self.s["avoid"]:
            named = set(allergen.split("_")) <= words
            if allergen in dish["allergens"] or (allergen not in guardrails.KNOWN_ALLERGENS and named):
                return False
        return True

    def _read_spice(self, f: Filters) -> None:
        """ "Even spicier" compares with what is on screen, and "level 5" is exact. A model guesses both."""
        said = query.parse(self.s["text"])
        if said.hotter:
            seen = self.s["options"] or self.s["cart"]["items"]
            f.min_spice, f.max_spice = min(5, max((d["spice_level"] or 0 for d in seen), default=3) + 1), None
        elif said.min_spice is not None or said.max_spice is not None:
            f.min_spice, f.max_spice = said.min_spice, said.max_spice
        elif said.spicy and (f.min_spice or 0) < 4 and (f.max_spice is None or f.max_spice > 2):
            f.min_spice, f.max_spice = 4, None  # a model once sent "from 0 to 5" for "something spicy"
        named = f.cuisine and query.tokens(f.cuisine) & query.tokens(self.s["text"])
        if (said.hotter or said.hottest) and not named:  # "the spiciest you have" is about every cuisine
            f.cuisine = None

    async def _find(self, what: str, f: Filters, quantity: int = 1) -> tuple[list[dict], str]:
        """Dishes for a wish, best first, and how well they match it."""
        said = query.parse(self.s["text"])
        what = taste.food_words(what)
        min_spice, max_spice = f.min_spice, f.max_spice
        if min_spice and max_spice is not None and min_spice > max_spice:
            # "Something hot for me" while dad eats mild: this dish is for the person asking.
            min_spice, max_spice = (None, max_spice) if said.mild else (min_spice, None)
        limit = self.s["limit"] // quantity if self.s["limit"] is not None else None
        prices = [p for p in (f.max_price, limit, said.max_price) if p is not None]
        avoid = " ".join(f"no {a.replace('_', ' ')}" for a in self.s["avoid"])
        label = what or f.restaurant or f.cuisine or "dishes you would like"
        found = await self.box.call(
            self.emit,
            f"Looking for {label}",
            "search_restaurants",
            query=" ".join(filter(None, [what, f.restaurant, avoid])) or None,
            cuisine=f.cuisine,
            veg_only=f.veg_only or said.veg,
            max_price=min(prices) if prices else None,
            # Read from the user's own words too, in case the model left a condition out.
            max_eta_minutes=f.max_eta_minutes or said.max_eta_minutes,
            min_spice=min_spice or (4 if said.spicy and max_spice is None else None),
            max_spice=max_spice or (2 if said.mild and min_spice is None else None),
            limit=20,
        )
        dishes = [
            {
                k: d[k]
                for k in ("dish_id", "name", "price", "veg_type", "spice_level", "rating", "eta_minutes")
            }
            | {"allergens": d["allergens"], "restaurant_id": r["restaurant_id"], "restaurant": r["name"]}
            | {"score": d["rating"] + r["rating"] / 2 - d["eta_minutes"] / 60}
            for r in found["restaurants"]
            for d in r["matching_dishes"]
            if self._allowed(d)
        ]
        if not f.cuisine and not query.parse(what).words:  # nothing specific, so use some food sense
            fits = taste.FEELINGS[f.feel or taste.feeling(self.s["text"])]
            for d in dishes:
                d["score"] += 3 * fits(base_name(d["name"]))
        if (self.s["search"].get("min_spice") or 0) >= 4 and not said.mild:
            for d in dishes:  # they wanted something spicy a moment ago, so prefer the hotter manchurian
                d["score"] += d["spice_level"] / 2
        if said.hottest:
            for d in dishes:
                d["score"] += 10 * d["spice_level"]
        dishes.sort(key=lambda d: (-d["score"], d["price"], d["dish_id"]))
        return dishes, found["match"] if dishes or found["match"] == "unsafe" else "none"

    async def _find_here(self, what: str, f: Filters, quantity: int) -> list[dict]:
        """The same wish, but only from the restaurant the cart is from."""
        cart = self.s["cart"]
        if not f.as_well or not cart["items"]:
            return []
        same = f.model_copy(update={"restaurant": cart["restaurant_name"]})
        dishes, match = await self._find(what, same, quantity)
        here = [d for d in dishes if d["restaurant_id"] == cart["restaurant_id"]]
        if match != "exact":
            return []
        same_again = [d for d in here if self._in_cart(d["dish_id"])]
        if same_again and query.parse(what).words and listen.wants_more(self.s["text"]):
            return same_again  # "one more manchurian" is the one in the cart
        return [d for d in here if d not in same_again]

    def _show(self, dishes: list[dict], title: str, quantity: int) -> list[dict]:
        """Up to four cards, as different from each other as possible."""
        cards: list[dict] = []
        for same in (0, 1, 2):  # first one of each dish, then repeats from other restaurants
            for d in dishes:
                repeats = [c for c in cards if base_name(c["name"]) == base_name(d["name"])]
                clash = any(c["restaurant_id"] == d["restaurant_id"] for c in repeats)
                if len(cards) < CARDS and len(repeats) == same and not clash and d not in cards:
                    cards.append(d)
        cards = [{k: v for k, v in c.items() if k != "score"} | {"number": n} for n, c in enumerate(cards, 1)]
        for badge, key, best in (
            ("Top rated", "rating", max), ("Best price", "price", min), ("Fastest", "eta_minutes", min)
        ):  # fmt: skip
            top = best(c[key] for c in cards)
            winners = [c for c in cards if c[key] == top]
            if len(cards) > 1 and len(winners) == 1 and "badge" not in winners[0]:
                winners[0]["badge"] = badge
        if [c["dish_id"] for c in cards] != [o["dish_id"] for o in self.s["options"]]:
            self.s["new_cards"] = True
            self.emit(("options", {"title": title, "dishes": cards}))
        self.s["options"], self.s["quantity"] = cards, quantity
        self.s["shown"] = [*self.s["shown"], *(c["dish_id"] for c in cards)][-60:]
        return [
            {
                k: c.get(k)
                for k in ("number", "name", "restaurant", "price", "spice_level", "eta_minutes", "badge")
            }
            for c in cards
        ]

    async def show_dishes(self, a: ShowDishes) -> None:
        self._read_spice(a)
        if a.restaurant or a.what != self.s["search"].get("what"):
            self.s["shown"] = []
        self.s["search"] = a.model_dump(exclude_none=True, exclude={"remember"})
        if here := await self._find_here(a.what, a, a.quantity):
            await self._offer(here, "exact", a.what, a, a.quantity)
            return
        dishes, match = await self._find(a.what, a, a.quantity)
        await self._offer(dishes, match, a.what, a, a.quantity)

    async def _offer(self, dishes: list[dict], match: str, what: str, f: Filters, quantity: int) -> None:
        """Show cards, being honest when they are not what was asked for."""
        if not dishes:
            dishes = await self._find_anything(f, quantity)
        if not dishes:
            limit = self.s["limit"]
            self._tell("found_nothing", asked_for=what, limit_rupees=limit)
            return
        why = {
            "closest": "Not available nearby. These are the closest dishes.",
            "unsafe": "It exists, but conflicts with the user's diet or allergies. These are safe instead.",
            "none": "Nothing matches the wish. These are good dishes that respect the limits.",
        }.get(match)
        title = "Safe for you instead" if match == "unsafe" else "Closest I found" if why else "Pick one"
        cards = self._show(dishes, title, quantity)
        did = "showed_cards" if self.s["new_cards"] else "same_cards_still_on_screen_so_recommend_one"
        conflict = (match == "unsafe" and self.s["new_cards"]) or None
        what = what or (f"{f.cuisine} food" if f.cuisine else "")
        self._tell(did, asked_for=what, honest_note=why, cards=cards, quantity=quantity, conflict=conflict)

    async def _find_anything(self, f: Filters, quantity: int) -> list[dict]:
        """Drop the wish itself, but keep the price, the spice level and every safety rule."""
        kept = f.model_dump(include={"max_price", "min_spice", "max_spice", "veg_only", "feel"})
        if f.cuisine == "Healthy":
            kept["feel"] = "light"
        dishes, _ = await self._find("", Filters(**kept), quantity)
        return dishes or (await self._find("", Filters(max_price=f.max_price), quantity))[0]

    async def show_more(self, a: ShowMore) -> None:
        if not self.s["search"]:
            await self.show_dishes(ShowDishes())
            return
        last = ShowDishes(**self.s["search"])
        self._read_spice(last)
        dishes, _ = await self._find(last.what, last, last.quantity)
        new = [d for d in dishes if d["dish_id"] not in self.s["shown"]]
        if not new:
            dishes = await self._find_anything(last, last.quantity)
            new = [d for d in dishes if d["dish_id"] not in self.s["shown"]]
        if new:
            cards = self._show(new, "More for you", last.quantity)
            self._tell("showed_cards", asked_for=last.what, cards=cards)
        else:
            self._tell("problem", why="There are no more dishes for this wish. Suggest changing the wish.")

    # --- changing the cart ---

    async def order_dishes(self, a: OrderDishes) -> None:
        cart = self.s["cart"]
        self._read_spice(a)
        if len(a.dishes) > 1:  # a model may repeat a dish that is already in the cart
            said, mine = (
                set(query.parse(self.s["text"]).words),
                [query.tokens(i["name"]) for i in cart["items"]],
            )
            old = [
                w
                for w in a.dishes
                if (t := query.tokens(w.what)) and not t & said and any(t <= m for m in mine)
            ]
            a.dishes = [w for w in a.dishes if w not in old] or a.dishes
        per_wish = []
        for wish in a.dishes:
            if here := await self._find_here(wish.what, a, wish.quantity):
                per_wish.append(here)
                continue
            dishes, match = await self._find(wish.what, a, wish.quantity)
            if a.as_well and cart["items"] and dishes and match == "exact":
                self._ask_to_start_again([_line(dishes[0], wish.quantity)], dishes[0])
                return
            # After "these are the closest", asking for one of them is an order, not a new search.
            if match == "closest" and self.s["options"]:
                shown = {o["dish_id"] for o in self.s["options"]}
                dishes = [d for d in dishes if d["dish_id"] in shown] or dishes
                match = "exact"
            if match != "exact":
                self.s["search"] = ShowDishes(what=wish.what).model_dump(exclude_none=True)
                await self._offer(dishes, match, wish.what, a, wish.quantity)
                return
            per_wish.append(dishes)

        spent = cart["total"] if a.as_well else 0
        chosen = self._from_one_restaurant(per_wish, [w.quantity for w in a.dishes], spent)
        if chosen is None and spent:
            left = max(0, self.s["limit"] - spent)
            picks = [min(dishes, key=lambda d: d["price"]) for dishes in per_wish]
            extra = sum(d["price"] * w.quantity for d, w in zip(picks, a.dishes, strict=True))
            self.s["offer"] = {
                "lines": [_line(d, w.quantity) for d, w in zip(picks, a.dishes, strict=True)],
                "restaurant_id": picks[0]["restaurant_id"],
                "restaurant": picks[0]["restaurant"],
                "new_limit": spent + extra,
            }
            self._tell(
                "problem",
                why=f"Only ₹{left} is left of the ₹{self.s['limit']} limit. The cheapest match is "
                f"{', '.join(d['name'] for d in picks)}, which makes the total ₹{spent + extra}. "
                "Nothing was added yet. Ask if they want to raise the limit.",
            )
            return
        if chosen is None:
            self._show(per_wish[0], "One restaurant at a time", a.dishes[0].quantity)
            self._tell(
                "problem",
                why="No single restaurant has all of these within the limit. Showing the first one.",
            )
            return
        lines = [_line(d, w.quantity) for d, w in zip(chosen, a.dishes, strict=True)]
        unnamed = {
            d["dish_id"]: w.quantity
            for d, w in zip(chosen, a.dishes, strict=True)
            if not query.tokens(base_name(d["name"])) <= query.tokens(self.s["text"])
        }
        await self._put(lines, chosen[0], keep=a.as_well)
        if self.s["cart_changed"] and len(unnamed) == len(lines) and not a.as_well:
            self.s["chosen_by_genie"] = unnamed

    def _from_one_restaurant(
        self, per_wish: list[list[dict]], quantities: list[int], spent: int
    ) -> list[dict] | None:
        """The best restaurant that has every dish, within the user's limit."""
        shared = set.intersection(*({d["restaurant_id"] for d in dishes} for dishes in per_wish))
        plans = []
        for restaurant in shared:
            menus = [[d for d in dishes if d["restaurant_id"] == restaurant] for dishes in per_wish]
            for pick in ([m[0] for m in menus], [min(m, key=lambda d: d["price"]) for m in menus]):
                total = sum(d["price"] * q for d, q in zip(pick, quantities, strict=True))
                if self.s["limit"] is None or spent + total <= self.s["limit"]:
                    plans.append((sum(d["score"] for d in pick), restaurant, pick))
        return max(plans, key=lambda p: p[:2])[2] if plans else None

    def _ask_to_start_again(self, lines: list[dict], dish: dict) -> None:
        self.s["offer"] = {"lines": lines} | {k: dish[k] for k in ("restaurant_id", "restaurant")}
        self._tell(
            "asked_to_start_a_new_cart",
            why="One order comes from one restaurant.",
            cart_is_from=self.s["cart"]["restaurant_name"],
            new_dish=lines[0]["name"],
            new_restaurant=dish["restaurant"],
        )

    async def _put(self, lines: list[dict], dish: dict, keep: bool, sure: bool = False) -> None:
        """Add dishes from one restaurant. Food the user chose is never thrown out without asking."""
        more = listen.wants_more(self.s["text"]) or "new_limit" in (self.s["offer"] or {})
        cart = self.s["cart"]
        mine = self.s["chosen_by_genie"]
        only_mine = bool(mine) and {i["dish_id"]: i["quantity"] for i in cart["items"]} == mine
        replace = only_mine and not keep
        if len(cart["items"]) == 1 and listen.wants_to_replace(self.s["text"]):
            replace = sure = True
        old = [i for i in cart["items"] if i["dish_id"] not in {line["dish_id"] for line in lines}]
        elsewhere = bool(cart["items"]) and cart["restaurant_id"] != dish["restaurant_id"]
        if elsewhere and not (sure or replace):
            self._ask_to_start_again(lines, dish)
            return

        # "Get me a manchurian" with one in the cart means one, not two. Only "one more" adds to it.
        if not elsewhere and not more:
            there = [line for line in lines if self._in_cart(line["dish_id"])]
            lines = [line for line in lines if line not in there]
            same = all(self._in_cart(line["dish_id"])["quantity"] == line["quantity"] for line in there)
            if there and same and not lines and not (replace and old):
                self.s["cart_changed"] = True  # nothing to change, but show the bill again
                self.s["options"], self.s["offer"] = [], None
                self._tell("already_in_the_cart", dishes=[f"{t['quantity']} x {t['name']}" for t in there])
                return
        else:
            there = []

        self._remember_cart()
        for line in there:
            await self._set(line["dish_id"], line["quantity"], line["name"])
        for n, line in enumerate(lines):
            self.s["cart"] = await self.box.call(
                self.emit,
                f"Adding {line['name']}",
                "add_to_cart",
                dish_id=line["dish_id"],
                quantity=line["quantity"],
                replace_cart=elsewhere and n == 0,
            )
        if replace and not elsewhere:
            for i in old:
                await self._set(i["dish_id"], 0, i["name"])
        replaced = [i["name"] for i in old] if elsewhere or replace else []
        self._changed()
        added = [f"{line['quantity']} x {line['name']}" for line in [*there, *lines]]
        self._tell("added", dishes=added, restaurant=dish["restaurant"], took_out=replaced)

    async def pick_option(self, a: PickOption) -> None:
        card = next((o for o in self.s["options"] if o["number"] == a.number), None)
        if card is None:
            self._tell("problem", why="That card is not on screen any more. Offer to look again.")
            return
        await self._put([_line(card, a.quantity or self.s["quantity"])], card, keep=False)

    def _remember_cart(self) -> None:
        self.s["before"] = [_line(i, i["quantity"]) for i in self.s["cart"]["items"]]

    def _changed(self) -> None:
        self.s["cart_changed"] = True
        self.s["chosen_by_genie"] = {}
        self.s["options"], self.s["offer"] = [], None
        self.emit(("cart", self.s["cart"]))

    async def _set(self, dish_id: str, quantity: int, name: str) -> None:
        label = f"Changing {name}" if quantity else f"Removing {name}"
        self.s["cart"] = await self.box.call(
            self.emit, label, "update_cart_item", dish_id=dish_id, quantity=quantity
        )

    def _in_cart(self, dish_id: str) -> dict | None:
        return next((i for i in self.s["cart"]["items"] if i["dish_id"] == dish_id.strip().upper()), None)

    async def change_cart(self, a: ChangeCart) -> None:
        lines = [(self._in_cart(c.dish_id), c.quantity) for c in a.changes]
        if any(line is None for line, _ in lines):
            self._tell("problem", why="That dish is not in the cart. Ask which dish the user means.")
            return
        self._remember_cart()
        for line, quantity in lines:
            await self._set(line["dish_id"], quantity, line["name"])
        self._changed()
        if not self.s["cart"]["items"] and await self._order_the_rest():
            return
        self._tell(
            "changed", now=[f"{i['quantity']} x {i['name']}" for i in self.s["cart"]["items"]] or "empty cart"
        )

    async def swap_dish(self, a: SwapDish) -> None:
        old = self._in_cart(a.dish_id)
        if old is None:
            self._tell("problem", why="That dish is not in the cart. Ask which dish the user means.")
            return
        menu = await self.box.call(
            self.emit, "Reading the menu", "get_menu", restaurant_id=self.s["cart"]["restaurant_id"]
        )
        spice, price = old["spice_level"], old["unit_price"]
        words = query.parse(a.what).words
        fits = [
            d
            for d in menu["dishes"]
            if self._allowed(d)
            and self._in_cart(d["dish_id"]) is None
            and (not a.milder or d["spice_level"] < spice)
            and (not a.spicier or d["spice_level"] > spice)
            and (not a.cheaper or d["price"] < price)
            and (a.min_spice is None or d["spice_level"] >= a.min_spice)
            and (a.max_spice is None or d["spice_level"] <= a.max_spice)
            and query.score(words, d["name"], "") == len(words)
        ]
        if not fits:
            self._tell(
                "problem", why=f"Nothing on this menu fits instead of {old['name']}. The cart is unchanged."
            )
            return
        kind = base_name(old["name"])
        new = min(fits, key=lambda d: (base_name(d["name"]) != kind, -d["rating"], d["price"], d["dish_id"]))
        self._remember_cart()
        self.s["cart"] = await self.box.call(
            self.emit,
            f"Adding {new['name']}",
            "add_to_cart",
            dish_id=new["dish_id"],
            quantity=old["quantity"],
        )
        await self._set(old["dish_id"], 0, old["name"])
        self._changed()
        self._tell(
            "swapped",
            took_out=f"{old['name']} (spice {spice}, ₹{price})",
            put_in=f"{new['name']} (spice {new['spice_level']}, ₹{new['price']})",
        )

    async def show_bill(self, a: ShowBill) -> None:
        if self.s["cart"]["items"]:
            self.s["cart_changed"] = True
        else:
            self._tell("problem", why="The cart is empty.")

    async def empty_cart(self, a: EmptyCart) -> None:
        self._remember_cart()
        for item in self.s["cart"]["items"]:
            await self._set(item["dish_id"], 0, item["name"])
        self._changed()
        if not await self._order_the_rest():
            self._tell("emptied_the_cart")

    async def _order_the_rest(self) -> bool:
        what = listen.wish_after_removing(self.s["text"])
        if not what:
            return False
        await self.order_dishes(OrderDishes(dishes=[Wanted(what=what)]))
        return True

    async def undo(self, a: Undo) -> None:
        before = self.s["before"]
        if before is None:
            self._tell("problem", why="There is nothing to undo.")
            return
        now = [_line(i, i["quantity"]) for i in self.s["cart"]["items"]]
        for item in self.s["cart"]["items"]:
            await self._set(item["dish_id"], 0, item["name"])
        for line in before:
            self.s["cart"] = await self.box.call(
                self.emit,
                f"Putting back {line['name']}",
                "add_to_cart",
                dish_id=line["dish_id"],
                quantity=line["quantity"],
            )
        self._changed()
        self.s["before"] = now  # undo again to go forward
        self._tell(
            "undid", now=[f"{i['quantity']} x {i['name']}" for i in self.s["cart"]["items"]] or "empty cart"
        )

    async def accept_offer(self) -> None:
        offer = self.s["offer"]
        if "new_limit" in offer:
            self.s["limit"] = offer["new_limit"]
        await self._put(offer["lines"], offer, keep="new_limit" in offer, sure="new_limit" not in offer)

    async def drop_unsafe(self) -> None:
        """Take out dishes that clash with an allergy the user mentioned after adding them."""
        unsafe = [i for i in self.s["cart"]["items"] if not self._allowed(i)]
        for item in unsafe:
            await self._set(item["dish_id"], 0, item["name"])
        if unsafe:
            self.emit(("cart", self.s["cart"]))
            why = f"The user avoids {', '.join(self.s['avoid'])}."
            self._tell("took_out", dishes=[i["name"] for i in unsafe], why=why)

    # --- group orders ---

    async def group_order(self, a: GroupOrder) -> None:
        restaurant_id = await self._restaurant_id(a.restaurant) if a.restaurant else None
        if a.restaurant and restaurant_id is None:
            self._tell("problem", why=f"No restaurant called {a.restaurant!r} was found.")
            return
        try:
            group = await self.box.call(
                self.emit, "Opening your group order", "open_group_order", restaurant_id=restaurant_id
            )
        except ToolError as error:
            if error.code != "GROUP_NEEDS_RESTAURANT":
                raise
            self.s["group"] = "wanted"
            self._tell(
                "problem",
                why="A group order needs a restaurant first. Ask what they feel like eating: they choose "
                "their own dish, and then it becomes a group order at that restaurant.",
            )
            return
        self.s["group"], self.s["group_shown"] = "open", group
        self.s["cart"] = await self.box.quiet("view_cart")  # its dishes may have moved into the group
        self.emit(("cart", self.s["cart"]))

    async def group_bill(self, a: GroupBill) -> None:
        self.s["bill_for_group"] = True

    # --- questions and orders ---

    async def _restaurant_id(self, name: str) -> str | None:
        found = await self.box.call(
            self.emit, f"Finding {name}", "search_restaurants", query=name, include_closed=True, limit=1
        )
        return found["restaurants"][0]["restaurant_id"] if found["match"] == "exact" else None

    async def read_menu(self, a: ReadMenu) -> str:
        restaurant_id = self.s["cart"]["restaurant_id"]
        if a.restaurant:
            restaurant_id = await self._restaurant_id(a.restaurant)
            if restaurant_id is None:
                return f"No restaurant called {a.restaurant!r} was found."
        if not restaurant_id:
            return "The cart is empty, so there is no current restaurant. Ask which one the user means."
        menu = await self.box.call(self.emit, "Reading the menu", "get_menu", restaurant_id=restaurant_id)
        lines = [
            f"{d['name']}: ₹{d['price']}, spice {d['spice_level']}, {d['veg_type']}, rated {d['rating']}"
            for d in menu["dishes"]
            if self._allowed(d)
        ]
        open_now = "open" if menu["restaurant"]["is_open"] else "closed"
        return f"{menu['restaurant']['name']} ({open_now})\n" + "\n".join(lines)

    async def track_order(self, a: TrackOrder) -> None:
        order = await self.box.call(self.emit, "Finding your order", "track_order")
        self._report(order)

    async def cancel_order(self, a: CancelOrder) -> None:
        latest = await self.box.quiet("track_order")
        order = await self.box.call(
            self.emit, "Cancelling your order", "cancel_order", order_id=latest["order_id"]
        )
        self._report(order)

    def _report(self, order: dict) -> None:
        self.s["checked_order"] = True
        self._tell(
            "checked_order",
            status=order["status"].replace("_", " ").lower(),
            dishes=[i["name"] for i in order["items"]],
            restaurant=order["restaurant_name"],
            can_still_cancel=order["can_cancel"],
        )

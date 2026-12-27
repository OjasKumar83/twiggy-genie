"""Carries out what the model chose, one MCP call at a time.

The model never handles dish ids from memory, prices, limits or the confirmation id. That keeps a fast model
safe: "something milder" is a comparison made here, not a guess.
"""

import re

from app.agent import claims, listen, taste
from app.agent.actions import (
    CARDS,
    Action,
    CancelOrder,
    ChangeCart,
    EmptyCart,
    Filters,
    GroupBill,
    GroupOrder,
    OrderDishes,
    PickOption,
    ReadMenu,
    ReadRestaurants,
    ShowBill,
    ShowDishes,
    ShowMore,
    SwapDish,
    Talk,
    TrackOrder,
    Undo,
    Wanted,
)
from app.agent.state import State
from app.agent.tools import Emit, ToolBox, ToolError
from app.db.models import User
from app.domain import guardrails, menus, query

ON_A_CARD = (
    "dish_id", "name", "price", "veg_type", "spice_level", "rating", "eta_minutes", "allergens"
)  # fmt: skip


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
            self._problem(error.code, str(error))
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
            claims.claims_action(a.text)
            or claims.offers_new_cart(a.text)
            or (claims.claims_order_placed(a.text) and not self.s["checked_order"])
        ):
            return "INVALID: Nothing was done, so do not say so. Call the tool that does it, or only answer."
        known = [*self.s["options"], *self.s["cart"]["items"]]
        known += [o for m in self.s["messages"] for o in m.get("options", [])]
        read = " ".join(m["content"] for m in self.s["exchange"])  # a menu, for example
        levels = {o["spice_level"] for o in known} | {int(n) for n in re.findall(r"spice (\d)", read)}
        prices = " ".join(re.findall(r"₹\s?[\d,]+|\d+", a.text)).replace(",", "")  # sums, so not checked
        if claims.calls_it_safe(a.text, [*self.s["options"], *self.s["cart"]["items"]]):
            return (
                "INVALID: That allergen is on the label of this dish. Say so plainly, or show other dishes."
            )
        if claims.is_untrue(a.text, prices, levels, bill=False):
            return (
                "INVALID: That is not in the facts. Spice goes up to 5, so look for hotter dishes with "
                "show_dishes and min_spice 5. Restaurants cook dishes as listed: never offer extra chilli."
            )
        self.emit(("text", {"delta": a.text}))
        self.s["reply"] = a.text
        return None

    def _tell(self, did: str, **facts) -> None:
        self.s["outcome"].append({"did": did} | {k: v for k, v in facts.items() if v not in (None, [], "")})

    def _problem(self, kind: str, why: str, dish: str | None = None) -> None:
        """`why` is for the model. `kind` picks the fixed sentence for when no model words it."""
        self._tell("problem", kind=kind, why=why, dish=dish)

    # --- finding dishes ---

    def _allowed(self, dish: dict) -> bool:
        words = query.tokens(dish["name"])
        for allergen in self.s["avoid"]:
            named = set(allergen.split("_")) <= words
            if allergen in dish["allergens"] or (allergen not in guardrails.KNOWN_ALLERGENS and named):
                return False
        if self.s["diet"] == "jain":
            found = menus.dish(dish["dish_id"])
            return bool(found) and guardrails.fits_diet("jain", found[0])
        return True

    def is_allowed(self, dish: dict, user: User | None = None) -> bool:
        """Fits what was said in this chat and, with a user, their profile too."""
        found = menus.dish(dish["dish_id"]) if user else None
        return self._allowed(dish) and not (found and not guardrails.is_safe(user, found[0]))

    def _read_spice(self, f: Filters) -> None:
        """ "Even spicier" compares with what is on screen, and "level 5" is exact. A model guesses both."""
        said = query.parse(self.s["text"])
        if said.hotter:
            seen = self.s["options"] or self.s["cart"]["items"]
            f.min_spice, f.max_spice = min(5, max((d["spice_level"] or 0 for d in seen), default=3) + 1), None
        elif said.min_spice is not None or said.max_spice is not None:
            f.min_spice, f.max_spice = said.min_spice, said.max_spice
        elif said.spicy and not said.mild and (f.min_spice or 0) < query.SPICY:
            # A model once sent "from 0 to 5" for "something spicy", and once "at most 2".
            f.min_spice, f.max_spice = query.SPICY, None
        named = f.cuisine and query.tokens(f.cuisine) & query.tokens(self.s["text"])
        if (said.hotter or said.hottest) and not named:  # "the spiciest you have" is about every cuisine
            f.cuisine = None

    async def _find(
        self, what: str, f: Filters, quantity: int = 1, any_price: bool = False
    ) -> tuple[list[dict], str]:
        """Dishes for a wish, best first, and how well they match it."""
        said = query.parse(self.s["text"])
        what = taste.food_words(what)
        min_spice, max_spice = f.min_spice, f.max_spice
        if min_spice and max_spice is not None and min_spice > max_spice:
            # "Something hot for me" while dad eats mild: this dish is for the person asking.
            min_spice, max_spice = (None, max_spice) if said.mild else (min_spice, None)
        limit = self.s["limit"] // quantity if self.s["limit"] is not None else None
        prices = [p for p in (f.max_price, limit, said.max_price) if p is not None and not any_price]
        avoid = " ".join(f"no {a.replace('_', ' ')}" for a in self.s["avoid"])
        label = what or f.restaurant or f.cuisine or "dishes you would like"
        found = await self.box.call(
            self.emit,
            f"Looking for {label}",
            "search_restaurants",
            query=" ".join(filter(None, [what, f.restaurant, avoid, self.s["diet"]])) or None,
            cuisine=f.cuisine,
            veg_only=f.veg_only or said.veg,
            max_price=min(prices) if prices else None,
            # Read from the user's own words too, in case the model left a condition out.
            max_eta_minutes=f.max_eta_minutes or said.max_eta_minutes,
            min_spice=min_spice or (query.SPICY if said.spicy and max_spice is None else None),
            max_spice=max_spice or (query.MILD if said.mild and min_spice is None else None),
            limit=20,
        )
        dishes = [
            {k: d[k] for k in ON_A_CARD} | {"restaurant_id": r["restaurant_id"], "restaurant": r["name"]}
            | {"score": d["rating"] + r["rating"] / 2 - d["eta_minutes"] / 60}
            for r in found["restaurants"]
            for d in r["matching_dishes"]
            if self._allowed(d)
        ]  # fmt: skip
        # Do not offer again what they just said no to, unless there is nothing else.
        dishes = [d for d in dishes if d["dish_id"] != self.s["turned_down"]] or dishes
        self._prefer(dishes, what, f, said)
        dishes.sort(key=lambda d: (-d["score"], d["price"], d["dish_id"]))
        return dishes, found["match"] if dishes or found["match"] == "unsafe" else "none"

    def _prefer(self, dishes: list[dict], what: str, f: Filters, said: query.ParsedQuery) -> None:
        """Raise the score of dishes that suit the moment, for wishes that several dishes match."""
        if not f.cuisine and not query.parse(what).words:  # nothing specific, so use some food sense
            fits = taste.FEELINGS[f.feel or taste.feeling(self.s["text"])]
            for d in dishes:
                d["score"] += 3 * fits(base_name(d["name"]))
        if (self.s["search"].get("min_spice") or 0) >= query.SPICY and not said.mild:
            for d in dishes:  # they wanted something spicy a moment ago, so prefer the hotter manchurian
                d["score"] += d["spice_level"] / 2
        if said.hottest:
            for d in dishes:
                d["score"] += 10 * d["spice_level"]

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
        self.s["search"] = a.model_dump(exclude_none=True, exclude={"remember", "allergies"})
        if here := await self._find_here(a.what, a, a.quantity):
            await self._offer(here, "exact", a.what, a, a.quantity)
            return
        dishes, match = await self._find(a.what, a, a.quantity)
        if match != "exact" and a.cuisine and not listen.food_words(self.s["text"]):
            # "Jain food, gluten free" names no cuisine. The model made one up, and nothing there fits.
            a.what, a.cuisine = "", None
            dishes, match = await self._find("", a, a.quantity)
        await self._offer(dishes, match, a.what, a, a.quantity)

    async def _offer(self, dishes: list[dict], match: str, what: str, f: Filters, quantity: int) -> None:
        """Show cards, being honest when they are not what was asked for."""
        wish = query.parse(what)
        what = " ".join(wish.words) if wish.avoid else what  # "without dairy" is not the name of a dish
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
        hottest = max(d["spice_level"] for d in dishes)
        too_mild = query.parse(self.s["text"]).spicy and hottest < query.SPICY
        if too_mild:
            why = "Nothing spicier fits their diet and limits."
        title = "Safe for you instead" if match == "unsafe" else "Closest I found" if why else "Pick one"
        cards = self._show(dishes, title, quantity)
        did = "showed_cards" if self.s["new_cards"] else "same_cards_still_on_screen_so_recommend_one"
        conflict = (match == "unsafe" and self.s["new_cards"]) or None
        what = what or (f"{f.cuisine} food" if f.cuisine else "")
        self._tell(
            did, asked_for=what, honest_note=why, cards=cards, quantity=quantity, conflict=conflict,
            hottest=hottest if too_mild else None,
        )  # fmt: skip

    async def _find_anything(self, f: Filters, quantity: int) -> list[dict]:
        """Drop the wish itself, but keep the price, the spice level and every safety rule."""
        kept = f.model_dump(include={"max_price", "min_spice", "max_spice", "veg_only", "feel"})
        if f.cuisine == "Healthy":
            kept["feel"] = "light"
        dishes, _ = await self._find("", Filters(**kept), quantity)
        if dishes:
            return dishes
        # The user's own "spicy" is read again in every search, so only an open range really drops it.
        dishes, _ = await self._find("", Filters(max_price=f.max_price, max_spice=5), quantity)
        if query.parse(self.s["text"]).spicy:  # then the hottest that fits is the closest
            for d in dishes:
                d["score"] += 10 * d["spice_level"]
        return dishes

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
            self._problem("no_more", "There are no more dishes for this wish. Suggest changing the wish.")

    # --- changing the cart ---

    async def order_dishes(self, a: OrderDishes) -> None:
        self._read_spice(a)
        self._name_the_dessert(a)
        wishes = self._without_repeats(a.dishes)
        found: list[tuple[Wanted, list[dict]]] = []
        missing = []
        for wish in wishes:
            dishes, match = await self._matches(wish, a)
            if a.as_well and match == "elsewhere":
                self._ask_to_start_again([_line(dishes[0], wish.quantity)], dishes[0])
                return
            if match != "exact" and len(wishes) == 1:
                self.s["search"] = ShowDishes(what=wish.what).model_dump(exclude_none=True)
                await self._offer(dishes, match, wish.what, a, wish.quantity)
                return
            if match == "exact":
                found.append((wish, dishes))
            else:
                missing.append(wish.what)
        if missing:  # one dish that nobody has must not cost them the others
            self._tell(
                "missing", dishes=missing, why="Nothing near them fits. Say plainly that it is missing."
            )
        if found:
            await self._order_from_one_place(found, a)

    async def _order_from_one_place(self, found: list[tuple[Wanted, list[dict]]], a: OrderDishes) -> None:
        wishes, per_wish = [w for w, _ in found], [dishes for _, dishes in found]
        quantities = [w.quantity for w in wishes]
        spent = self.s["cart"]["total"] if a.as_well else 0
        chosen = self._from_one_restaurant(per_wish, quantities, spent)
        if chosen is None and (
            cheapest := self._from_one_restaurant(per_wish, quantities, spent, any_price=True)
        ):
            self._ask_for_a_higher_limit(cheapest, quantities, spent)
            return
        if chosen is None:  # each kind of restaurant has its own dishes, so show one of each to start with
            self._show([dishes[0] for dishes in per_wish], "One restaurant at a time", quantities[0])
            self._problem("different_places", "No single restaurant has all of these. Showing one of each.")
            return
        lines = [_line(d, q) for d, q in zip(chosen, quantities, strict=True)]
        said = query.tokens(self.s["text"])
        unnamed = {
            line["dish_id"]: line["quantity"]
            for line in lines
            if not query.tokens(base_name(line["name"])) <= said
        }
        await self._put(lines, chosen[0], keep=a.as_well)
        if self.s["cart_changed"] and len(unnamed) == len(lines) and not a.as_well:
            self.s["chosen_by_genie"] = unnamed

    def _name_the_dessert(self, a: OrderDishes) -> None:
        """ "Add a dessert too": a model may order "something" and forget to say what."""
        if listen.wants_dessert(self.s["text"]) and not a.cuisine:
            for wish in a.dishes:
                if not query.parse(wish.what).words:
                    wish.what = "dessert"

    def _without_repeats(self, wishes: list[Wanted]) -> list[Wanted]:
        """A model may repeat a dish that is already in the cart, next to the new one the user named."""
        if len(wishes) < 2:
            return wishes
        said = set(query.parse(self.s["text"]).words)
        in_cart = [query.tokens(i["name"]) for i in self.s["cart"]["items"]]

        def repeated(wish: Wanted) -> bool:
            words = query.tokens(wish.what)
            return bool(words) and not words & said and any(words <= name for name in in_cart)

        return [w for w in wishes if not repeated(w)] or wishes

    async def _matches(self, wish: Wanted, a: OrderDishes) -> tuple[list[dict], str]:
        """Dishes for one wish and how well they match. "elsewhere": the cart is from another restaurant."""
        if here := await self._find_here(wish.what, a, wish.quantity):
            return here, "exact"
        dishes, match = await self._find(wish.what, a, wish.quantity)
        if match in ("closest", "none") and self.s["limit"] is not None:
            # It may only be too expensive. Then the honest answer is what it would cost.
            dearer, found = await self._find(wish.what, a, wish.quantity, any_price=True)
            if found == "exact" and query.parse(wish.what).words:
                dishes, match = dearer, "exact"
        if match == "exact" and dishes and a.as_well and self.s["cart"]["items"]:
            return dishes, "elsewhere"
        if match == "closest" and self.s["options"]:
            # After "these are the closest", asking for one of them is an order, not a new search.
            shown = {o["dish_id"] for o in self.s["options"]}
            return [d for d in dishes if d["dish_id"] in shown] or dishes, "exact"
        return dishes, match

    def _ask_for_a_higher_limit(self, picks: list[dict], quantities: list[int], spent: int) -> None:
        lines = [_line(d, q) for d, q in zip(picks, quantities, strict=True)]
        total = spent + sum(d["price"] * q for d, q in zip(picks, quantities, strict=True))
        self.s["offer"] = {
            "lines": lines,
            "restaurant_id": picks[0]["restaurant_id"],
            "restaurant": picks[0]["restaurant"],
            "new_limit": total,
        }
        self._tell("too_expensive", why="Nothing was added yet. Ask if they want to raise the limit.")

    def _from_one_restaurant(
        self, per_wish: list[list[dict]], quantities: list[int], spent: int, any_price: bool = False
    ) -> list[dict] | None:
        """The best restaurant that has every dish, within the limit. With `any_price`, the cheapest."""
        shared = set.intersection(*({d["restaurant_id"] for d in dishes} for dishes in per_wish))
        plans = []
        for restaurant in shared:
            menu = [[d for d in dishes if d["restaurant_id"] == restaurant] for dishes in per_wish]
            for pick in ([m[0] for m in menu], [min(m, key=lambda d: d["price"]) for m in menu]):
                total = sum(d["price"] * q for d, q in zip(pick, quantities, strict=True))
                if any_price:
                    plans.append((-total, restaurant, pick))
                elif self.s["limit"] is None or spent + total <= self.s["limit"]:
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
        there = [] if elsewhere or more else [line for line in lines if self._in_cart(line["dish_id"])]
        lines = [line for line in lines if line not in there]
        same = all(self._in_cart(line["dish_id"])["quantity"] == line["quantity"] for line in there)
        if there and same and not lines and not (replace and old):
            self.s["cart_changed"] = True  # nothing to change, but show the bill again
            self.s["options"], self.s["offer"] = [], None
            self._tell("already_in_the_cart", dishes=[f"{t['quantity']} x {t['name']}" for t in there])
            return

        self._remember_cart()
        for line in there:
            await self._set(line["dish_id"], line["quantity"], line["name"])
        for n, line in enumerate(lines):
            await self._add(line, replace_cart=elsewhere and n == 0)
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
            self._problem("card_gone", "That card is not on screen any more. Offer to look again.")
            return
        await self._put([_line(card, a.quantity or self.s["quantity"])], card, keep=False)

    def _remember_cart(self) -> None:
        self.s["before"] = [_line(i, i["quantity"]) for i in self.s["cart"]["items"]]

    def _changed(self) -> None:
        self.s["cart_changed"] = True
        self.s["chosen_by_genie"] = {}
        self.s["options"], self.s["offer"] = [], None
        self.emit(("cart", self.s["cart"]))

    async def _add(self, line: dict, label: str = "Adding", replace_cart: bool = False) -> None:
        self.s["cart"] = await self.box.call(
            self.emit,
            f"{label} {line['name']}",
            "add_to_cart",
            dish_id=line["dish_id"],
            quantity=line["quantity"],
            replace_cart=replace_cart,
        )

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
            self._problem("not_in_cart", "That dish is not in the cart. Ask which dish the user means.")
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
            self._problem("not_in_cart", "That dish is not in the cart. Ask which dish the user means.")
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
            self._problem("no_swap", "Nothing on this menu fits. The cart is unchanged.", old["name"])
            return
        kind = base_name(old["name"])
        new = min(fits, key=lambda d: (base_name(d["name"]) != kind, -d["rating"], d["price"], d["dish_id"]))
        self._remember_cart()
        await self._add(_line(new, old["quantity"]))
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
            self._problem("empty_cart", "The cart is empty.")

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
            self._problem("nothing_to_undo", "There is nothing to undo.")
            return
        now = [_line(i, i["quantity"]) for i in self.s["cart"]["items"]]
        for item in self.s["cart"]["items"]:
            await self._set(item["dish_id"], 0, item["name"])
        for line in before:
            await self._add(line, "Putting back")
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

    async def drop_unsafe(self, user: User | None = None) -> list[str]:
        """Take out dishes that clash with an allergy or a diet the user mentioned after adding them."""

        unsafe = [i for i in self.s["cart"]["items"] if not self.is_allowed(i, user)]
        for item in unsafe:
            await self._set(item["dish_id"], 0, item["name"])
        names = [i["name"] for i in unsafe]
        if unsafe:
            self.s["before"] = None  # undo must not bring it back
            self.emit(("cart", self.s["cart"]))
            self._tell("took_out", dishes=names, why="It does not fit their diet or allergies.")
        return names

    # --- group orders ---

    async def group_order(self, a: GroupOrder) -> None:
        restaurant_id = await self._restaurant_id(a.restaurant) if a.restaurant else None
        if a.restaurant and restaurant_id is None:
            self._problem("no_restaurant", "No restaurant with that name was found.", a.restaurant)
            return
        try:
            group = await self.box.call(
                self.emit, "Opening your group order", "open_group_order", restaurant_id=restaurant_id
            )
        except ToolError as error:
            if error.code != "GROUP_NEEDS_RESTAURANT":
                raise
            self.s["group"] = "wanted"
            self._problem(
                "group_needs_food",
                "A group order needs a restaurant first. Ask what they feel like eating: they choose "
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

    async def read_restaurants(self, a: ReadRestaurants) -> str | None:
        found = await self.box.call(
            self.emit, "Comparing restaurants", "search_restaurants",
            query=self.s["diet"] or None, cuisine=a.cuisine, include_closed=True, limit=10,
        )  # fmt: skip
        rated = found["restaurants"]
        if rated and listen.asks_for_the_best_restaurant(self.s["text"]):
            top = [r for r in rated if r["rating"] == rated[0]["rating"]]
            best_open = next((r for r in rated if r["is_open"]), None)
            self._tell(
                "compared_restaurants",
                best=[r["name"] for r in top],
                rating=top[0]["rating"],
                is_open=any(r["is_open"] for r in top),
                open=best_open["name"] if best_open else "",
                open_rating=best_open["rating"] if best_open else 0,
            )
            return None
        lines = [
            f"{r['name']}: rated {r['rating']}, {r['cuisine']}, {'open' if r['is_open'] else 'closed'} now"
            for r in rated
        ]
        return "Best rated first, of those with dishes this user can eat:\n" + "\n".join(lines)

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

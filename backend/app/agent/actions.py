"""What Genie can do, as tools for the model. The model picks one; hands.py carries it out."""

import re
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, model_validator

CARDS = 4
_WORDS_FOR_NOTHING = {"", "none", "null", "undefined", "any", "n/a"}

Quantity = Annotated[int, Field(ge=1, le=50)]


class Action(BaseModel):
    remember: str | None = Field(
        None, description="A new lasting fact the user just shared, such as 'dad cannot eat spicy food'"
    )
    allergies: list[str] = []  # explained in the prompt once, not in every tool. Code makes them rules

    @model_validator(mode="before")
    @classmethod
    def _drop_blanks(cls, data: Any) -> Any:
        """Some models write "None" for a field they do not need."""
        if isinstance(data, dict):
            if isinstance(data.get("allergies"), str):
                data = data | {"allergies": re.split(r"\s*,\s*", data["allergies"])}
            if heard := data.get("allergies"):
                data = data | {"allergies": [a for a in heard if str(a).lower() not in _WORDS_FOR_NOTHING]}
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


class ReadRestaurants(Action):
    """Compare restaurants, for questions such as "which restaurant is rated highest?"."""

    cuisine: str | None = Field(None, description="Only if the user named a kind of food")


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
    "undo": Undo, "read_menu": ReadMenu, "read_restaurants": ReadRestaurants,
    "track_order": TrackOrder, "cancel_order": CancelOrder,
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

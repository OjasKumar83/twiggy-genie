"""Quick replies under Genie's message. Each one is something that will work if tapped right now."""

from app.agent.state import State
from app.agent.taste import part_of_day

# These need no model: tapping one goes straight to the action.
_ACTIONS = {
    "show me more": ("show_more", {}),
    "undo that": ("undo", {}),
    "track my order": ("track_order", {}),
    "cancel my order": ("cancel_order", {}),
    "show my bill": ("show_bill", {}),
    "empty my cart": ("empty_cart", {}),
    "clear it": ("empty_cart", {}),
    "empty it": ("empty_cart", {}),
    "cart khali kar do": ("empty_cart", {}),
    "कार्ट खाली कर दो": ("empty_cart", {}),
    "clear my cart": ("empty_cart", {}),
    "clear the cart": ("empty_cart", {}),
    "keep my cart": ("show_bill", {}),
    "start a group order": ("group_order", {}),
    "add it to the group order": ("group_order", {}),
    "how is the group order going": ("group_order", {}),
    "show the group bill": ("group_bill", {}),
}
# These are about the one dish on the bill.
_ABOUT_THE_DISH = {
    "make it two": lambda dish_id: ("change_cart", {"changes": [{"dish_id": dish_id, "quantity": 2}]}),
    "something milder": lambda dish_id: ("swap_dish", {"dish_id": dish_id, "milder": True}),
    "something cheaper": lambda dish_id: ("swap_dish", {"dish_id": dish_id, "cheaper": True}),
}
_HINDI = {
    "Yes, order": "हाँ, ऑर्डर कर दो", "Yes, start a new cart": "हाँ, नया कार्ट",
    "Yes, raise it": "हाँ, बढ़ा दो",
    "Keep my cart": "पुराना कार्ट रखो",
    "Make it two": "दो कर दो", "Something milder": "कुछ कम तीखा", "Something cheaper": "कुछ सस्ता",
    "Undo that": "पहले जैसा कर दो", "Show me more": "और दिखाओ", "The cheapest one": "सबसे सस्ता वाला",
    "The mildest one": "सबसे कम तीखा वाला", "Track my order": "मेरा ऑर्डर कहाँ है",
    "Cancel my order": "ऑर्डर कैंसल कर दो", "My usual": "मेरा हमेशा वाला", "Something spicy": "कुछ तीखा",
    "Start a group order": "ग्रुप ऑर्डर शुरू करो", "Add it to the group order": "ग्रुप ऑर्डर में जोड़ दो",
    "Show the group bill": "ग्रुप का बिल दिखाओ", "How is the group order going": "ग्रुप ऑर्डर कैसा चल रहा है",
    "Something light": "कुछ हल्का", "Something sweet": "कुछ मीठा", "Show my bill": "मेरा बिल दिखाओ",
    "Empty my cart": "मेरा कार्ट खाली कर दो",
}  # fmt: skip
_BY_TIME = {
    "breakfast time": "Breakfast ideas", "lunch time": "Lunch under ₹300",
    "evening snack time": "A quick snack",
    "dinner time": "Dinner under ₹300", "late night": "A late-night bite",
}  # fmt: skip

_ENGLISH = {hindi: english for english, hindi in _HINDI.items()}


def in_english(text: str) -> str:
    """A tapped Hindi chip means the same as its English twin. Other text stays as it is."""
    return _ENGLISH.get(text.strip(), text)


def shortcut(text: str, state: State) -> tuple[str, dict] | None:
    said = text.strip().rstrip(".!").lower()
    items = state["cart"]["items"]
    if state["bill"] and not state["bill"].get("for_group") and len(items) == 1 and said in _ABOUT_THE_DISH:
        return _ABOUT_THE_DISH[said](items[0]["dish_id"])
    return _ACTIONS.get(said)


def to_begin(usual: list[dict]) -> list[str]:
    ideas = [_BY_TIME[part_of_day()], "Something spicy", "Something light", "Something sweet"]
    return (["My usual", *ideas] if usual else ideas)[:4]


def _about_the_bill(state: State, cart: list[dict]) -> list[str]:
    chips = ["Yes, order"]
    if state["group"]:
        chips.append("Start a group order" if state["group"] == "wanted" else "Add it to the group order")
    if len(cart) == 1 and cart[0]["quantity"] == 1:
        chips.append("Make it two")
    if any((i["spice_level"] or 0) >= 3 for i in cart):
        chips.append("Something milder")
    return [*chips, "Something cheaper" if len(cart) == 1 else "Undo that"]


def suggest(state: State, usual: list[dict]) -> list[str]:
    cart = state["cart"]["items"]
    if state["order"] or any(o.get("can_still_cancel") for o in state["outcome"]):
        chips = ["Track my order", "Cancel my order"]
    elif state["offer"]:
        chips = [
            "Yes, raise it" if "new_limit" in state["offer"] else "Yes, start a new cart",
            "Keep my cart",
        ]
    elif state["group_shown"]:
        chosen = any(person["items"] for person in state["group_shown"]["people"])
        chips = ["Show the group bill", "How is the group order going"][0 if chosen else 1 :]
    elif state["bill"] and state["bill"].get("for_group"):
        chips = ["Yes, order", "How is the group order going"]
    elif state["bill"]:
        chips = _about_the_bill(state, cart)
    elif state["declined"] and cart:
        chips = ["Show my bill", "Empty my cart"]
    elif state["options"]:
        chips = ["Show me more", "The cheapest one"]
        if len({o["spice_level"] for o in state["options"]}) > 1:
            chips.append("The mildest one")
    elif cart:
        chips = ["Show my bill", "Undo that"] if state["before"] is not None else ["Show my bill"]
    else:
        chips = to_begin(usual)
    if state["reply_in"].startswith("Hindi"):
        chips = [_HINDI.get(c, c) for c in chips]
    return chips[:4]

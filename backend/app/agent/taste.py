"""A little food sense, so that "dinner" does not mean a dessert and "not too heavy" does not mean butter
chicken. It only changes the order of suggestions. A dish the user asked for is never hidden by it."""

import re
from datetime import datetime
from zoneinfo import ZoneInfo

INDIA = ZoneInfo("Asia/Kolkata")
SWEET = {"Chocolate Brownie", "Fruit Custard", "Gulab Jamun", "Peanut Chikki", "Rasmalai"}
SNACK = {
    "Bhel Puri", "Chicken Kathi Roll", "Dabeli", "Pani Puri", "Pav Bhaji", "Vada Pav", "Medu Vada",
    "Sprouts Chaat", "Fish Fry", "Veg Manchurian", "Chilli Paneer",
}  # fmt: skip
LIGHT = {
    "Idli Sambar", "Rava Upma", "Lemon Rice", "Medu Vada", "Masala Dosa", "Quinoa Salad", "Sprouts Chaat",
    "Paneer Tikka Salad", "Grilled Chicken Bowl", "Millet Khichdi", "Bhel Puri",
}  # fmt: skip
FEELINGS = {
    "light": lambda name: name in LIGHT,
    "snack": lambda name: name in SNACK,
    "meal": lambda name: name not in SWEET | SNACK,
}
_SAID = {
    "light": ("light", "healthy", "breakfast", "halka", "nashta", "naashta", "हल्का", "नाश्ता"),
    "snack": ("snack", "snacks", "munch", "chai"),
    "meal": ("dinner", "lunch", "meal", "filling", "supper", "khana", "खाना"),
}
_NOT_FOOD = {w for words in _SAID.values() for w in words} | {
    "heavy",
    "ideas",
    "late",
    "night",
    "bite",
    "quick",
}


def part_of_day() -> str:
    hour = datetime.now(INDIA).hour
    if hour < 5 or hour >= 23:
        return "late night"
    if hour < 11:
        return "breakfast time"
    if hour < 16:
        return "lunch time"
    return "evening snack time" if hour < 19 else "dinner time"


def feeling(text: str) -> str:
    """What kind of eating the user has in mind, from their words or else from the clock."""
    words = set(re.findall(r"[\w\u0900-\u097F]+", text.lower()))
    if re.search(r"\bnot (?:too |so |very )?heavy\b", text.lower()):
        return "light"
    for kind, said in _SAID.items():
        if words & set(said):
            return kind
    now = part_of_day()
    return {"breakfast time": "light", "evening snack time": "snack"}.get(now, "meal")


def food_words(what: str) -> str:
    """ "dinner" and "something light" are moods, not dishes, so they must not be searched for."""
    return " ".join(w for w in what.split() if w.lower().strip(".,!?") not in _NOT_FOOD)

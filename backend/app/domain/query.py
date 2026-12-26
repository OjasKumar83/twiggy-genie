"""Turn free text such as "spicy veg biryani under 300, no peanuts" into filters plus name words.

People and models describe food; menus only name it. Without this, "spicy" finds nothing because no
dish is called spicy.
"""

import re
from dataclasses import dataclass, field

from app.domain.guardrails import normalise_allergens

_SPICY = {"spicy", "hot", "teekha", "tikha", "teekhi", "masaledar"}
_MILD = {"mild", "bland"}
_VEG = {"veg", "vegetarian", "veggie", "shakahari"}
_NONVEG = {"nonveg", "nonvegetarian"}
_SYNONYMS = {"sweet": "dessert", "meetha": "dessert", "mithai": "dessert"}
_FILLER = set(
    "a an and any the of for from in on at to with me my i want get give order find some something food dish "
    "meal item restaurant place near nearby best good nice tasty top please lunch dinner breakfast snack "
    "option rupee rs inr none null pure only cheap light quick fast that which arrive arriving deliver "
    "delivered people person one two three four five six seven eight nine ten "
    "kuch khana chahiye mangwa do bhai ka ki ke mujhe acha".split()
)
_PRICE = re.compile(
    r"\b(?:under|below|within|upto|up to|less than|max)\s*(?:₹|rs\.?|inr)?\s*(\d{2,5})\b(?!\s*min)"
)
_MINUTES = re.compile(r"\b(?:in|within|under)?\s*(\d{1,3})\s*(?:min|mins|minutes)\b")
_SERVES = re.compile(r"\bfor\s+\d+\b")  # "for 2" is a head count, not part of a name
_AVOID = re.compile(r"\b(?:no|without|avoid)\s+([a-z]+(?:\s+nuts?)?)|\b([a-z]+)[\s-]free\b")


@dataclass
class ParsedQuery:
    words: list[str] = field(default_factory=list)
    spicy: bool = False
    mild: bool = False
    veg: bool = False
    nonveg: bool = False
    jain: bool = False
    max_price: int | None = None
    max_eta_minutes: int | None = None
    avoid: list[str] = field(default_factory=list)


def _singular(word: str) -> str:
    return word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word


def tokens(text: str) -> set[str]:
    return {_singular(t) for t in re.findall(r"[a-z0-9]+", text.lower())}


def matches(word: str, name_tokens: set[str]) -> bool:
    """Whole words, or the start of one. Numbers must match exactly: "7" is not "77"."""
    if word in name_tokens or _SYNONYMS.get(word) in name_tokens:
        return True
    return len(word) >= 3 and not word.isdigit() and any(t.startswith(word) for t in name_tokens)


def score(words: list[str], dish_and_cuisine: str, restaurant: str) -> int:
    """How many words match. One shared word does not name a restaurant: a search for biryani must not
    return the desserts of "Biryani Express"."""
    food, place = tokens(dish_and_cuisine), tokens(restaurant)
    names_place = sum(w in place for w in words) >= 2
    return sum(matches(w, food) or (names_place and w in place) for w in words)


def parse(text: str | None) -> ParsedQuery:
    result = ParsedQuery()
    rest = re.sub(r"\bnon[\s-]?veg", "nonveg", (text or "").lower())
    if found := _MINUTES.search(rest):
        result.max_eta_minutes = int(found[1])
        rest = _MINUTES.sub(" ", rest)
    if found := _PRICE.search(rest):
        result.max_price = int(found[1])
        rest = _PRICE.sub(" ", rest)
    rest = _SERVES.sub(" ", rest)
    result.avoid = normalise_allergens([a or b for a, b in _AVOID.findall(rest)])
    rest = _AVOID.sub(" ", rest)

    for raw in re.findall(r"[a-z0-9]+", rest):
        word = _singular(raw)
        if raw in _SPICY:
            result.spicy = True
        elif raw in _MILD:
            result.mild = True
        elif raw in _VEG:
            result.veg = True
        elif raw in _NONVEG:
            result.nonveg = True
        elif raw == "jain":
            result.jain = True
        elif raw not in _FILLER and word not in _FILLER:
            result.words.append(word)
    return result

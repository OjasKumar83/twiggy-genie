"""Turn free text such as "spicy veg biryani under 300, no peanuts" into filters plus name words.

People and models describe food; menus only name it. Without this, "spicy" finds nothing because no
dish is called spicy.
"""

import re
from dataclasses import dataclass, field
from functools import lru_cache

from app.domain import hindi
from app.domain.guardrails import ALLERGEN_WORDS, FOODS_WITH_ALLERGENS, normalise_allergens

SPICY, MILD = 4, 2  # what plain "spicy" and "mild" mean, on a scale from 0 to 5
_FLAGS = {  # words that say something about a dish without naming it
    "spicy": "spicy", "hot": "spicy", "teekha": "spicy", "tikha": "spicy", "teekhi": "spicy",
    "masaledar": "spicy", "mild": "mild", "bland": "mild", "veg": "veg", "vegetarian": "veg",
    "veggie": "veg", "shakahari": "veg", "nonveg": "nonveg", "nonvegetarian": "nonveg", "jain": "jain",
    "vegan": "vegan",
}  # fmt: skip
SYNONYMS = {"sweet": "dessert", "meetha": "dessert", "mithai": "dessert"}
_HUNDRED = re.compile(rf"(?<!\S)({'|'.join(hindi.HUNDREDS)})\s+(?:sau|सौ|सो)(?!\S)")
_FILLER = set(
    "a an and any the of for from in on at to with me my i want get give order find some something food dish "
    "meal item restaurant place near nearby best good nice tasty top please lunch dinner breakfast snack "
    "option rupee rs inr none null pure only cheap light quick fast that which arrive arriving deliver "
    "delivered people person one two three four five six seven eight nine ten "
    "kuch khana chahiye mangwa do bhai ka ki ke mujhe acha "
    "se kam andar tak aur ya nahi mat bina bahut hai allergy allergic level zyada sabse".split()
)
_RUPEES = r"(?:₹|\brs\.?|\binr)"
_PRICE = re.compile(
    # "under 300", "budget of 300", "max ₹300"
    rf"\b(?:under|below|within|upto|up to|less than|not more than|max|maximum|budget(?: is| of)?)"
    rf"\s*{_RUPEES}?\s*"
    r"(\d{2,5})\b(?!\s*min)"
    # "300 or less", "300 rupees max", "300 ke andar", "300 tak"
    r"|(\d{2,5})\s*(?:rupees?|rupaye|rupay|rupaiye|rs\.?|inr|/-)?\s*"
    r"(?:or less|or under|max|maximum|ke andar|ke under|se kam|tak)\b"
    # "₹300" or "300 rupees" on its own, unless it is a lower limit
    rf"|(?<!above )(?<!over )(?<!than )(?:{_RUPEES}\s*(\d{{2,5}})\b|\b(\d{{2,5}})\s*(?:rupees?|rs)\b)"
)
# "not spicy", "less spicy", "too hot for me", "bina mirchi" all ask for mild food.
_NOT_SPICY = re.compile(
    r"\b(?:not|nothing|non|less|no|low|without|too|kam|bina)[\s-]+(?:too |very |so |that |much )*"
    r"(?:spicy|spice|spices|hot|teekha|tikha|teekhi|mirchi)\b"
    # "he can't handle spice", "she doesn't eat very spicy food"
    r"|\b(?:can'?t|cannot|can not|don'?t|do not|doesn'?t|does not|won'?t|never|hates?|dislikes?)\s+"
    r"(?:(?:handle|eat|take|like|have|want|tolerate|enjoy|stand|make it)\s+)?"
    r"(?:(?:too|very|so|that|much|any)\s+)*"
    r"(?:spicy|spices?|hot|chill?i(?:es)?|teekha|tikha|mirchi)\b"
    r"|\b(?:zyada |bahut )?(?:spicy|teekha|tikha|teekhi)\s+(?:nahi|mat)\b"
)
_HOT = r"(?:spicy|spice|hot|teekh[aei]|tikh[aei])"
# "level 5 spicy", "spice level 4", "spice 5", "under level 3"
_SPICE_LEVEL = re.compile(
    rf"\b(?:(under|below|max|maximum|up to|upto|at most)\s+)?(?:{_HOT}\s+)?(?:level|lvl)\s*([0-5])\b"
    rf"(?:\s+{_HOT}\b)?"
    rf"|\bspice\s+([0-5])\b|\b([0-5])\s+level\b(?:\s+{_HOT}\b)?"
)
_HOTTEST = re.compile(
    rf"\b(?:spiciest|hottest|(?:extra|super|extremely|max|maximum)\s+{_HOT}|sabse\s+(?:zyada\s+)?{_HOT})\b"
)
_HOTTER = re.compile(
    rf"\b(?:spicier|hotter|more\s+{_HOT}|zyada\s+{_HOT}|aur\s+(?:bhi\s+)?zyada\s+{_HOT}|aur\s+bhi\s+{_HOT})\b"
)
_JOINED = re.compile(r"\b(veg|paneer|chicken|masala|mutton)(?!eta|gie)(?=[a-z]{4})")  # "vegmanchurian"
_MINUTES = re.compile(r"\b(?:in|within|under)?\s*(\d{1,3})\s*(?:min|mins|minutes)\b")
_SERVES = re.compile(r"\bfor\s+\d+\b")  # "for 2" is a head count, not part of a name
_ANY = r"(?:(?:any|all|the|a|some|most|kind of|type of)\s+)*"
_AVOID = re.compile(rf"\b(?:no|without|avoid)\s+{_ANY}([a-z]+(?:\s+nuts?)?)|\b([a-z]+)[\s-]free\b")
_ALLERGEN = rf"\b(?:{'|'.join([*ALLERGEN_WORDS, *hindi.ALLERGENS.values()])})s?\b"
_FOOD = rf"\b(?:{'|'.join([*ALLERGEN_WORDS, *hindi.ALLERGENS.values(), *FOODS_WITH_ALLERGENS])})s?\b"
_ALLERGENS = rf"{_ALLERGEN}(?:(?:\s*,\s*|\s+)(?:(?:and|or|aur|ya)\s+)?(?:to\s+)?{_ALLERGEN})*"
_FOODS = _ALLERGENS.replace(_ALLERGEN, _FOOD)
_ILL = r"(?:sick|ill|unwell|vomit|itch|swell|(?:a\s+)?(?:rash|hives|reaction))"
# "I'm not allergic to peanuts" is no allergy at all.
_NO_ALLERGY = re.compile(
    rf"\b(?:not|never|no longer|isn'?t|no)\s+(?:{_FOOD}\s+)?(?:allergic|intolerant|allerg(?:y|ies))\b"
    rf"(?:\s+(?:to|from)\s+{_ANY}{_FOODS})?"
)
# Said as an allergy, so foods count too: "allergic to paneer" means all dairy.
_STATED = re.compile(
    r"\b(?:allergic|allergy|allergies|intolerant|intolerance|sensitive|reaction)"
    rf"(?:\s*[:\-]\s*|\s+(?:(?:to|is|are|from)\s+)?){_ANY}({_FOODS})"
    rf"|({_FOODS})\s+(?:mak(?:e|es)\s+me\s+{_ILL}|giv(?:e|es)\s+me\s+{_ILL})\b"
    rf"|({_FOODS})[\s-]+(?:(?:se|ki|ka|ke)\s+)?(?:(?:mujhe|bahut|bohot|is|are|an|my)\s+)*"
    r"(?:allergy|allergies|allergic|allergen|intoleran(?:t|ce))\b(?!\s+nahi)"
    rf"|\b(?:can'?t|cannot|can not)\s+(?:tolerate|digest|handle)\s+{_ANY}({_FOODS})"
    r"|\b(co?eliac)\b"
)
# However it is worded, a food and a reaction in one sentence are an allergy: "I get hives from groundnuts".
_REACTION = re.compile(
    r"\b(?:allerg\w*|intoleran\w*|anaphyla\w*|hives|rash(?:es)?|itch\w*|swell\w*|swollen|vomit\w*"
    r"|throw up|sick(?! of)|unwell|epipen|react(?:s|ion|ions)? (?:badly )?to|(?:can'?t|cannot) breathe"
    r"|kills? me|hospital|bimar|khujli)\b"
)
_FINE = re.compile(r"\b(?:not|never|no|isn'?t|don'?t|doesn'?t|without|nahi)\b")
# An allergy we know, in the ways people say it. Only the foods next to these words count: in "allergic to
# peanuts, get me prawn curry" the prawns are wanted.
_ALLERGY = re.compile(
    rf"\b(?:no|without|avoid|bina)\s+{_ANY}({_ALLERGENS})"
    rf"|\b(?:can'?t|cannot|can not|don'?t|do not|never)\s+(?:eat|have|take)\s+{_ANY}({_ALLERGENS})"
    # "anda nahi", "mungfali ke bina"
    rf"|({_ALLERGENS})\s+(?:(?:se|ki|ka|ke)\s+)?(?:(?:mujhe|bahut|bohot|is|are)\s+)*(?:nahi|mat|bina)\b"
)


def _in_english(allergen: str) -> str:
    return next((name for name, s in hindi.ALLERGENS.items() if re.fullmatch(s, allergen)), allergen)


@dataclass
class ParsedQuery:
    words: list[str] = field(default_factory=list)
    spicy: bool = False
    hotter: bool = False  # than what was shown
    hottest: bool = False
    min_spice: int | None = None  # an exact level, from 0 to 5
    max_spice: int | None = None
    mild: bool = False
    veg: bool = False
    vegan: bool = False
    nonveg: bool = False
    jain: bool = False
    max_price: int | None = None
    max_eta_minutes: int | None = None
    avoid: list[str] = field(default_factory=list)
    allergies: list[str] = field(default_factory=list)  # the part of `avoid` said as an allergy


def _singular(word: str) -> str:
    return word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word


@lru_cache(maxsize=8192)
def tokens(text: str) -> frozenset[str]:
    """The words of a name. Remembered, because every search compares the same few thousand names."""
    return frozenset({_singular(t) for t in re.findall(r"[a-z0-9]+", text.lower())})


def matches(word: str, name_tokens: frozenset[str]) -> bool:
    """Whole words, or the start of one. Numbers must match exactly: "7" is not "77"."""
    if word in name_tokens or SYNONYMS.get(word) in name_tokens:
        return True
    return len(word) >= 3 and not word.isdigit() and any(t.startswith(word) for t in name_tokens)


def score(words: list[str], dish_and_cuisine: str, restaurant: str) -> int:
    """How many words match. One shared word does not name a restaurant: a search for biryani must not
    return the desserts of "Biryani Express"."""
    food, place = tokens(dish_and_cuisine), tokens(restaurant)
    names_place = sum(w in place for w in words) >= 2
    return sum(matches(w, food) or (names_place and w in place) for w in words)


def in_menu_words(text: str) -> str:
    """Lower case, in English letters, with "teen sau" as 300 and "vegmanchurian" as two words."""
    text = re.sub(r"[\u0900-\u0963]+", lambda m: hindi.MENU_WORDS.get(m[0], m[0]), text)
    text = re.sub(r"\bnon[\s-]?veg", "nonveg", text.lower().replace("’", "'"))
    text = _JOINED.sub(r"\1 ", text)
    return _HUNDRED.sub(lambda m: str(hindi.HUNDREDS[m[1]]), text)


# Each step below fills in what it understands and returns the text without it. The order matters: "in 30
# minutes" has to go before prices are read, and "not spicy" before "spicy".


def _read_limits(rest: str, result: ParsedQuery) -> str:
    if found := _MINUTES.search(rest):
        result.max_eta_minutes = int(found[1])
        rest = _MINUTES.sub(" ", rest)
    if found := _PRICE.search(rest):
        result.max_price = int(next(filter(None, found.groups())))
        rest = _PRICE.sub(" ", rest)
    return rest


def _read_spice(rest: str, result: ParsedQuery) -> str:
    if _NOT_SPICY.search(rest):
        result.mild = True
        rest = _NOT_SPICY.sub(" ", rest)
    if found := _SPICE_LEVEL.search(rest):
        level = int(next(filter(None, found.groups()[1:])))
        # "Level 5" is a wish for heat, so 5 is the least. "Level 2" means 2.
        result.min_spice = None if found[1] else level
        result.max_spice = level if found[1] or level < SPICY else None
        rest = _SPICE_LEVEL.sub(" ", rest)
    result.hottest = bool(_HOTTEST.search(rest))
    result.hotter = not result.hottest and bool(_HOTTER.search(rest))
    if result.hottest or result.hotter:
        result.spicy = True
        rest = _HOTTER.sub(" ", _HOTTEST.sub(" ", rest))
    return rest


def _read_allergies(rest: str, result: ParsedQuery) -> str:
    rest = _NO_ALLERGY.sub(" ", rest)
    stated = [_in_english(a) for found in _STATED.finditer(rest) for a in re.findall(_FOOD, found[0])]
    rest = _STATED.sub(" ", rest)
    for sentence in re.split(r"[.!?;\n]|,(?! ?(?:and|or)\b)", rest):
        if _REACTION.search(sentence) and not _FINE.search(sentence) and re.search(_FOOD, sentence):
            stated += [_in_english(a) for a in re.findall(_FOOD, sentence)]
            rest = rest.replace(sentence, " ")
    known = [_in_english(a) for found in _ALLERGY.finditer(rest) for a in re.findall(_ALLERGEN, found[0])]
    rest = _ALLERGY.sub(" ", rest)
    named = [a or b for a, b in _AVOID.findall(rest)]
    result.allergies = normalise_allergens(stated)
    result.avoid = sorted({*result.allergies, *normalise_allergens(known + named, foods=False)})
    return _AVOID.sub(" ", rest)


def _read_words(rest: str, result: ParsedQuery) -> None:
    for raw in re.findall(r"[a-z0-9]+", rest):
        word = _singular(raw)
        if raw in _FLAGS:
            setattr(result, _FLAGS[raw], True)
        elif raw not in _FILLER and word not in _FILLER:
            result.words.append(word)
    if result.vegan:  # the menus have no label for it, but vegetarian without dairy is the same
        result.veg = True
        result.avoid = sorted({*result.avoid, "dairy"})


def allergens_named(text: str) -> set[str]:
    """Every allergen a sentence mentions, for whatever reason."""
    found = [_in_english(a) for a in re.findall(_ALLERGEN, in_menu_words(text))]
    return set(normalise_allergens(found))


def parse(text: str | None) -> ParsedQuery:
    result = ParsedQuery()
    rest = _read_limits(in_menu_words(text or ""), result)
    rest = _read_spice(rest, result)
    rest = _read_allergies(_SERVES.sub(" ", rest), result)
    _read_words(rest, result)
    return result

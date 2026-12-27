"""Turn free text such as "spicy veg biryani under 300, no peanuts" into filters plus name words.

People and models describe food; menus only name it. Without this, "spicy" finds nothing because no
dish is called spicy.
"""

import re
from dataclasses import dataclass, field
from functools import lru_cache

from app.domain.guardrails import ALLERGEN_WORDS, normalise_allergens

_SPICY = {"spicy", "hot", "teekha", "tikha", "teekhi", "masaledar"}
_MILD = {"mild", "bland"}
_VEG = {"veg", "vegetarian", "veggie", "shakahari"}
_NONVEG = {"nonveg", "nonvegetarian"}
SYNONYMS = {"sweet": "dessert", "meetha": "dessert", "mithai": "dessert"}
# Menus are in English letters, so a request in Hindi script is read as these.
_FROM_HINDI = {
    "मीठा": "meetha", "मीठी": "meetha", "मिठाई": "mithai", "तीखा": "teekha", "तीखी": "teekha",
    "मसालेदार": "spicy", "मसाला": "masala", "डोसा": "dosa", "इडली": "idli", "वड़ा": "vada", "उपमा": "upma",
    "बिरयानी": "biryani", "पनीर": "paneer", "चिकन": "chicken", "मटन": "mutton", "मछली": "fish",
    "झींगा": "prawn", "अंडा": "egg", "दाल": "dal", "चावल": "rice", "छोले": "chole", "पाव": "pav",
    "भाजी": "bhaji", "पुरी": "puri", "पराठा": "paratha", "खिचड़ी": "khichdi", "थाली": "thali",
    "नूडल्स": "noodles", "सलाद": "salad", "गुलाब": "gulab", "जामुन": "jamun", "रसमलाई": "rasmalai",
    "शाकाहारी": "veg", "वेज": "veg", "जैन": "jain", "नान": "naan", "रोटी": "roti", "टिक्का": "tikka",
    "लेवल": "level", "ज़्यादा": "zyada", "ज्यादा": "zyada", "सबसे": "sabse",
    "मिर्च": "mirchi", "मिर्ची": "mirchi", "तीखे": "teekha",
    # Limits and allergies. Some spellings are how Whisper writes the word.
    "के": "ke", "से": "se", "कम": "kam", "अंदर": "andar", "अन्दर": "andar", "तक": "tak", "मिनट": "min",
    "रुपये": "rupees", "रुपए": "rupees", "रुपे": "rupees", "रूपये": "rupees", "रूपीस": "rupees",
    "बिना": "bina", "नहीं": "nahi", "मत": "mat", "और": "aur", "या": "ya", "बहुत": "bahut",
    "एलर्जी": "allergy", "अलर्जी": "allergy", "आलर्जी": "allergy", "ऐलर्जी": "allergy", "एलर्जिक": "allergic",
    "मूंगफली": "peanut", "मूँगफली": "peanut", "मुंगफली": "peanut", "मुंखफली": "peanut", "मूंखफली": "peanut",
    "मुगफली": "peanut", "दूध": "milk", "डेयरी": "dairy", "अंडे": "egg", "अण्डा": "egg", "अण्डे": "egg",
    "झींगे": "prawn", "काजू": "kaju", "बादाम": "badam", "अखरोट": "akhrot", "पिस्ता": "pista",
    "नट्स": "nuts", "गेहूं": "wheat", "गेहूँ": "wheat", "ग्लूटेन": "gluten", "सोया": "soy",
}  # fmt: skip
# The same allergens as people write them in Hinglish. Only allergies use these: "kaju katli" is a dish.
_FROM_HINGLISH = {
    "peanut": r"m(?:oo|u)ng?(?:f|ph)al(?:i|ee)", "milk": "d(?:oo|u)dh",
    "egg": "and[ae]y?", "prawn": "jhinga|jhinge", "cashew": "kaju",
    "almond": "badaam|badam", "walnut": "akhrot", "pistachio": "pista", "wheat": "gehu|gehun",
}  # fmt: skip
_HUNDREDS = {
    "ek": 100, "एक": 100, "do": 200, "दो": 200, "teen": 300, "तीन": 300, "chaar": 400, "char": 400,
    "चार": 400, "paanch": 500, "panch": 500, "पांच": 500, "पाँच": 500, "chhe": 600, "छह": 600, "saat": 700,
    "सात": 700, "aath": 800, "आठ": 800, "nau": 900, "नौ": 900, "dedh": 150, "डेढ़": 150,
    "dhai": 250, "ढाई": 250,
}  # fmt: skip
_HUNDRED = re.compile(rf"(?<!\S)({'|'.join(_HUNDREDS)})\s+(?:sau|सौ|सो)(?!\S)")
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
    r"\b(?:not|non|less|no|low|without|too|kam|bina)[\s-]+(?:too |very |so |that |much )*"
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
_AVOID = re.compile(r"\b(?:no|without|avoid)\s+([a-z]+(?:\s+nuts?)?)|\b([a-z]+)[\s-]free\b")
_ALLERGEN = rf"\b(?:{'|'.join([*ALLERGEN_WORDS, *_FROM_HINGLISH.values()])})s?\b"
_ALLERGENS = rf"{_ALLERGEN}(?:(?:\s*,\s*|\s+)(?:(?:and|or|aur|ya)\s+)?(?:to\s+)?{_ALLERGEN})*"
# An allergy we know, in the ways people say it. Only the foods next to these words count: in "allergic to
# peanuts, get me prawn curry" the prawns are wanted.
_ALLERGY = re.compile(
    rf"\b(?:no|without|avoid|bina|allergic|allergy|allergies)\s+(?:to\s+|from\s+)?({_ALLERGENS})"
    rf"|\b(?:can'?t|cannot|can not|don'?t|do not|never)\s+(?:eat|have|take)\s+({_ALLERGENS})"
    # "peanut allergy", "mungfali se bahut allergy hai", "anda nahi", "mungfali ke bina"
    rf"|({_ALLERGENS})\s+(?:(?:se|ki|ka|ke)\s+)?(?:(?:mujhe|bahut|bohot|is|are)\s+)*"
    r"(?:(?:allergy|allergies|allergic|allergen)\b(?!\s+nahi)|nahi\b|mat\b|bina\b)"
)


def _in_english(allergen: str) -> str:
    return next((name for name, s in _FROM_HINGLISH.items() if re.fullmatch(s, allergen)), allergen)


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
    nonveg: bool = False
    jain: bool = False
    max_price: int | None = None
    max_eta_minutes: int | None = None
    avoid: list[str] = field(default_factory=list)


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


def parse(text: str | None) -> ParsedQuery:
    result = ParsedQuery()
    text = re.sub(r"[\u0900-\u0963]+", lambda m: _FROM_HINDI.get(m[0], m[0]), text or "")
    rest = re.sub(r"\bnon[\s-]?veg", "nonveg", text.lower().replace("’", "'"))
    rest = _JOINED.sub(r"\1 ", rest)
    rest = _HUNDRED.sub(lambda m: str(_HUNDREDS[m[1]]), rest)
    if found := _MINUTES.search(rest):
        result.max_eta_minutes = int(found[1])
        rest = _MINUTES.sub(" ", rest)
    if found := _PRICE.search(rest):
        result.max_price = int(next(filter(None, found.groups())))
        rest = _PRICE.sub(" ", rest)
    if _NOT_SPICY.search(rest):
        result.mild = True
        rest = _NOT_SPICY.sub(" ", rest)
    if found := _SPICE_LEVEL.search(rest):
        level = int(next(filter(None, found.groups()[1:])))
        # "Level 5" is a wish for heat, so 5 is the least. "Level 2" means 2.
        result.min_spice = None if found[1] else level
        result.max_spice = level if found[1] or level < 4 else None
        rest = _SPICE_LEVEL.sub(" ", rest)
    result.hottest = bool(_HOTTEST.search(rest))
    result.hotter = not result.hottest and bool(_HOTTER.search(rest))
    if result.hottest or result.hotter:
        result.spicy = True
        rest = _HOTTER.sub(" ", _HOTTEST.sub(" ", rest))
    rest = _SERVES.sub(" ", rest)
    known = [_in_english(a) for found in _ALLERGY.finditer(rest) for a in re.findall(_ALLERGEN, found[0])]
    rest = _ALLERGY.sub(" ", rest)
    result.avoid = normalise_allergens(known + [a or b for a, b in _AVOID.findall(rest)])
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

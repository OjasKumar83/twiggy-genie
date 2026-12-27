"""What plain code can understand by itself: the language, limits, allergies and which dish the user means.

Anything handled here needs no model at all, so it is instant and always works the same way.
"""

import re

from app.domain import guardrails, query

# --- which language to answer in ---

HINDI, HINGLISH, ENGLISH = (
    "Hindi, in Devanagari script",
    "Hinglish: spoken Hindi in English letters",
    "English",
)
_HINGLISH = set(
    "kuch kya hai haan nahi nahin bhai yaar mujhe mera meri mere chahiye chaiye khilao khana khane "
    "khaana kar karo kardo do dedo wala wali wale ke ka ki mein aur bhi teekha tikha meetha mitha accha "
    "acha sasta zyada thoda abhi jaldi mangwa mangao bhej batao dikhao kitna kitne kaunsa pehla doosra "
    "dusra teesra theek ha arre arey arhe yeh ye yahi isko iska isme usme mei mere toh fir phir kyu kyun "
    "hoga hogi raha rahi gaya gayi diya laga lagao mangva kaun kaunsi sa se hain ho aap aapka aapke "
    "aapki tumhara tumhari ek liye".split()
)
_ENGLISH_WORDS = set(
    "where what which how is it the i me my want show get order with for something anything do you".split()
)


def in_hindi_script(text: str) -> bool:
    return any("\u0900" <= c <= "\u097f" for c in text)


def language(text: str, before: str = ENGLISH) -> str:
    """The language to answer in. A short "2" or "ok" does not change it."""
    if in_hindi_script(text):
        return HINDI
    words = re.findall(r"[a-z]+", text.lower())
    known = sum(w in _HINGLISH for w in words)
    if known >= 2 or (known and len(words) <= 3 and words != ["do"]):
        return HINGLISH
    return ENGLISH if len(words) > 3 or sum(w in _ENGLISH_WORDS for w in words) >= 2 else before


# --- limits and allergies ---

# A food outside our known allergens, such as "allergic to kiwi". `query` finds the known ones.
_ALLERGIC = re.compile(r"\ballerg(?:ic|y)\s+to\s+([a-z]+(?:\s+nuts?)?)")
_EACH = re.compile(r"\b(?:each|per|apiece)\b")


def allergens_to_avoid(text: str) -> list[str]:
    low = text.lower()
    return query.parse(text).avoid + guardrails.normalise_allergens(_ALLERGIC.findall(low))


def total_limit(text: str) -> int | None:
    """A limit for the whole order. "Under 200 each" is about one dish, so it does not count."""
    return None if _EACH.search(text.lower()) else query.parse(text).max_price


# --- food, and wishes without any ---

_VAGUE = set(
    "something anything some nice good tasty delicious yummy great food eat eating hungry i im i'm m am "
    "want would like to get give me a an order please now really very so feed craving kuch accha acha "
    "achha khana khane ka ko hai do dedo de chahiye bhook bhookh lagi mujhe khilao mangwao hi hey hello "
    "genie कुछ अच्छा खाना चाहिए भूख लगी है मुझे".split()
)


def food_words(text: str) -> str:
    """The food in a message, for when no model can read it: "bhai kuch biryani khilao" is "biryani"."""
    chatter = (_VAGUE | _HINGLISH) - query.SYNONYMS.keys()
    return " ".join(w for w in query.parse(text).words if w not in chatter)


def is_vague(text: str) -> bool:
    """ "Something nice" or "I'm hungry": nothing to search for, so the right move is to ask."""
    words = re.findall(r"[\w'\u0900-\u097F]+", text.lower().replace("’", "'"))
    return bool(words) and all(w in _VAGUE for w in words)


_THIS = re.compile(r"\b(?:ye|yeh|yahi|this|it|isme|iska)\b|यह|ये|इसमें")
_ANY = re.compile(r"\b(?:kuch|koi|any|anything|something|else|dish(?:es)?)\b|कुछ|कोई")


def asks_level_of_this(text: str) -> int | None:
    """ "Is this level 5?" is about the dish they are ordering. "Is anything level 5?" is a search."""
    low = text.lower()
    return query.parse(text).min_spice if _THIS.search(low) and not _ANY.search(low) else None


def only_wants_heat(text: str) -> bool:
    """ "Is anything level 5?" or "something even hotter" names no food, so code can look it up."""
    wish = query.parse(text)
    rest = set(food_words(text).split()) - {"there", "is", "are", "else", "even", "have", "got", "bhi"}
    return (
        bool(_ANY.search(text.lower())) and not rest and ((wish.min_spice or 0) >= query.SPICY or wish.hotter)
    )


# --- what to do with the cart, an order or a group ---

_MORE = re.compile(
    r"\b(?:more(?!\s+(?:spicy|hot))|another|extra|again|also|too|as well|add|aur|bhi|phir se|fir se)\b|और"
)
_REPLACE = re.compile(
    r"\b(?:removed?|instead|replaced?|drop|took out|swapped|"
    r"hata\w*|nikaal\w*|nikal\w*|chh?od\w*)\b|हटा|निकाल|की जगह|छोड़"
)
_WHERE = re.compile(
    r"\b(?:where(?:'s| is)|track|status|(?:kahan|kaha|kidhar)(?! se)|kab)\b.*\border\b"
    r"|\border\b.*\b(?:status|kahan|kaha|kidhar|kab)\b"
    r"|(?:ऑर्डर|order).*(?:कहाँ|कहां|कहा|कब)"
)
_GROUP = re.compile(
    r"\b(?:group|link|invite|join|share)\b|\b(?:each|everyone|friends?|they)\b.*\b(?:own|pick|choose|add)\b"
    r"|\b(?:sab|dost|doston?|log)\b.*\b(?:khud|apna|apni)\b|ग्रुप|लिंक|अपना-अपना"
)


def wants_more(text: str) -> bool:
    """ "One more manchurian" adds to the cart. "Get me a manchurian" does not, if one is already there."""
    return bool(_MORE.search(text.lower()))


def wants_to_replace(text: str) -> bool:
    """ "Remove this and get me pani puri": the user has already agreed to lose what is in the cart."""
    return bool(_REPLACE.search(text.lower()))


def wish_after_removing(text: str) -> str:
    """ "Remove this and get me vada pav" has a second half. Some models carry out only the first."""
    if not wants_to_replace(text):
        return ""
    halves = re.split(r"\b(?:and|aur|then|phir)\b|और|,", text.lower())
    return food_words(halves[-1]) if len(halves) > 1 and not wants_to_replace(halves[-1]) else ""


def asks_where_the_order_is(text: str) -> bool:
    return bool(_WHERE.search(text.lower().replace("’", "'")))


def is_about_a_group(text: str) -> bool:
    """Friends choosing for themselves. "4 biryanis for me and my friends" is an ordinary order."""
    return bool(_GROUP.search(text.lower()))


# --- which dish on screen ---

_ORDINALS = {
    1: "1 1st first one pehla pehli पहला पहली", 2: "2 2nd second doosra dusra doosri dusri दूसरा दूसरी",
    3: "3 3rd third teesra tisra teesri तीसरा तीसरी", 4: "4 4th fourth chautha chauthi चौथा चौथी",
}  # fmt: skip
_NUMBER = {word: n for n, words in _ORDINALS.items() for word in words.split() if word != "one"}
_PICK_FILLER = set(
    "the one option number no i ll will take have want give me go with lets let s get add please pls ok okay "
    "yes yeah sounds good looks great nice that this is to for my cart like wala wali de do dedo chahiye "
    "वाला वाली दे दो चाहिए".split()
)
_BY = {
    "cheapest": ("price", min), "cheaper": ("price", min), "sasta": ("price", min), "sabse": (None, None),
    "mildest": ("spice_level", min), "milder": ("spice_level", min), "spiciest": ("spice_level", max),
    "fastest": ("eta_minutes", min), "quickest": ("eta_minutes", min), "nearest": ("eta_minutes", min),
    "best": ("rating", max), "last": ("number", max),
}  # fmt: skip


def which_option(text: str, options: list[dict]) -> int | None:
    """The card meant by "the second one" or "the cheapest". None if the message says anything more."""
    words = re.findall(r"[a-z0-9]+|[\u0900-\u097F]+", text.lower())
    if not options or not words or len(words) > 10:
        return None
    # "one" is a number only when nothing else is: "the second one".
    numbers = {_NUMBER[w] for w in words if w in _NUMBER}
    rules = [_BY[w] for w in words if w in _BY and _BY[w][0]]
    rest = [w for w in words if w not in _NUMBER and w not in _BY and w not in _PICK_FILLER]
    if rest or len(numbers) + len(rules) != 1:
        return None
    if numbers:
        number = numbers.pop()
        return number if number <= len(options) else None
    key, best = rules[0]
    return best(options, key=lambda o: o[key])["number"]

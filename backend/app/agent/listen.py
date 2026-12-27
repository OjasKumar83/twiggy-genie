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
    "aapki tumhara tumhari ek liye hoon hun hum".split()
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
    # "do" is give or two in Hindi, but not in "ok do it".
    words = re.findall(
        r"[a-z]+", re.sub(r"\bdo (?=(?:it|that|this|you|not|i|we|they|so)\b)", "", text.lower())
    )
    known = sum(w in _HINGLISH for w in words)
    if known >= 2 or (known and len(words) <= 3 and words != ["do"]):
        return HINGLISH
    return ENGLISH if len(words) > 3 or sum(w in _ENGLISH_WORDS for w in words) >= 2 else before


# --- limits and allergies ---

# A food outside our known allergens, such as "allergic to kiwi". `query` finds the known ones.
_ALLERGIC = re.compile(r"\ballerg(?:ic|y)\s+to\s+(?:(?:any|all|the)\s+)?([a-z]+(?:\s+nuts?)?)")
_NO_ALLERGY = re.compile(r"\b(?:not|never|no longer|isn'?t|no)\s+allerg(?:ic|y)\b")
_EACH = re.compile(r"\b(?:each|per|apiece)\b")


_NOT_A_FOOD = set("it that this them these those anything something everything nothing some many few".split())
# Whose allergy is it? Only the user's own goes into their profile.
_SOMEONE_ELSE = re.compile(
    r"\b(?:my|our|meri|mera|mere)\s+(?:\w+\s+)?(?:son|daughter|wife|husband|partner|mom|mum|mother|dad|father|"
    r"papa|mummy|friends?|kids?|child|children|baby|brother|sister|guests?|colleague|boss|roommate|flatmate|"
    r"girlfriend|boyfriend|family|beta|beti|biwi|pati|dost|bhai|behen)\b"
    r"|\b(?:he|she|his|her|him|they|their|uske|uski|usko|unko)\b"
)
_DIET = r"(?:jain|vegan|vegetarian|veg|eggetarian|eggitarian|shakahari)"
_MY_DIET = re.compile(
    rf"(?<!\S)(?:i'?m|i am|we'?re|we are|main|mai|mein|hum|मैं|मै|हम)\s+"
    rf"(?:(?:a|an|also|strict|strictly|pure|actually|shuddh)\s+)*({_DIET})\b(?!\s+(?:food|today|tonight))"
    rf"|\b(?:i only eat|i eat only|my diet is|i follow a)\s+(?:pure\s+)?({_DIET})\b"
    r"|\b(i don'?t eat (?:any\s+)?(?:meat|nonveg))\b"
)
_JAIN = re.compile(
    r"(?<!not )(?<!non )(?<!non-)\bjain\b(?! nahi)"
    r"|\b(?:no|without) onions?\s*(?:,|and|or)\s*garlic\b"
)
_MEAT = re.compile(r"\b(?:chicken|mutton|fish|prawns?|crab|egg|nonveg|rogan josh)\b")
_ABOUT_THEM = set(
    "btw hey is are have has had got get severe severely badly really very bad also not eat please note "
    "remember so careful by the way just know fyi mujhe mera meri hoon hun hu only strict strictly pure be "
    "since kindly from now".split()
)


_WISH = re.compile(
    r"\b(?:something|food(?! allerg)|meal|khana|suggest|ideas?|dinner|lunch|breakfast|snacks?|hungry"
    r"|bhook\w*|kuch|dikhao|mangwa\w*|order|get me|show|find|i want|craving)\b|कुछ|भूख|दिखाओ|मंगवा|चाहिए"
)


def allergens_to_avoid(text: str) -> list[str]:
    unknown = [a for a in _ALLERGIC.findall(text.lower()) if a not in _NOT_A_FOOD]
    known = query.parse(text).avoid
    if known and query.parse(text).allergies:
        return known
    return sorted(
        {*known, *guardrails.normalise_allergens([] if _NO_ALLERGY.search(text.lower()) else unknown)}
    )


def own_allergies(text: str) -> list[str]:
    """ "I'm allergic to peanuts" is a fact about the user. "No peanuts" or "my son is allergic" is not."""
    if _SOMEONE_ELSE.search(text.lower()):
        return []
    wish = query.parse(text)
    stated = sorted({*wish.allergies, "dairy"}) if wish.vegan and own_diet(text) else wish.allergies
    if stated or not _ALLERGIC.search(text.lower()):
        return stated
    return allergens_to_avoid(text)


def is_about_someone_else(text: str) -> bool:
    return bool(_SOMEONE_ELSE.search(text.lower()))


def says_allergic(text: str) -> bool:
    return bool(_ALLERGIC.search(text.lower()))


def own_diet(text: str) -> str | None:
    """ "I'm Jain", in the words of a profile. Someone else's diet counts only for this chat."""
    found = _MY_DIET.search(query.in_menu_words(text))
    if not found or _SOMEONE_ELSE.search(text.lower()):
        return None
    said = found[1] or found[2]
    if said in (None, "vegan", "shakahari"):
        return "veg"
    return guardrails.normalise_diet(said)


def wants_jain(text: str) -> bool:
    return bool(_JAIN.search(query.in_menu_words(text)))


def names_meat(text: str) -> bool:
    return bool(_MEAT.search(query.in_menu_words(text)))


def is_only_a_rule(text: str) -> bool:
    """An allergy or a diet and nothing to order, so there is nothing for a model to decide."""
    wish = query.parse(text)
    unknown = {w for a in allergens_to_avoid(text) for w in a.split("_")}
    people = set(re.findall(r"\w+", " ".join(m[0] for m in _SOMEONE_ELSE.finditer(text.lower()))))
    rest = {w for w in wish.words if w not in _VAGUE | _HINGLISH | _ABOUT_THEM | unknown | people}
    low = text.lower()
    about_somebody = wish.allergies or own_diet(text) or _ALLERGIC.search(low) or _SOMEONE_ELSE.search(low)
    if not about_somebody or _WISH.search(low):  # "jain food, gluten free" is something to look for
        return False
    more = wish.spicy or wish.mild or wish.max_price or wish.max_eta_minutes or wish.min_spice
    return "?" not in text and not rest and not more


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
    chatter = (_VAGUE | _HINGLISH | {"main"}) - query.SYNONYMS.keys()
    return " ".join(w for w in query.parse(text).words if w not in chatter)


def has_a_clear_wish(text: str) -> bool:
    """ "Kuch teekha khilao" or "something under 200" can be searched for, so there is nothing to ask."""
    wish = query.parse(text)
    return "?" not in text and bool(_WISH.search(text.lower())) and bool(wish.spicy or wish.max_price)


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


def wants_dessert(text: str) -> bool:
    return bool({"dessert", *query.SYNONYMS} & set(query.parse(text).words))


def only_adds_a_dessert(text: str) -> bool:
    """ "Add a dessert too" names no other food, so nobody has to guess what to add."""
    rest = (
        set(food_words(text).split())
        - {"dessert", *query.SYNONYMS}
        - {"add", "too", "also", "well", "another"}
    )
    return wants_dessert(text) and wants_more(text) and not rest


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


_NOT_THIS = re.compile(
    r"\b(?:not|don'?t (?:want|like)|do not (?:want|like)) (?:this|that|it|these)\b(?! (?:spicy|hot|now|yet))"
    r"|\b(?:something|anything) else\b|\ba different (?:one|dish)\b"
    r"|\b(?:ye|yeh|yahi|isko)(?: wal[ai])? (?:nahi|nahin|mat)\b|\b(?:kuch|koi) (?:aur|doosra|dusra)\b"
    r"|(?:यह|ये)(?: वाल[ाी])? नहीं|(?:कुछ|कोई) (?:और|दूसरा)"
)
_AS_WELL = re.compile(r"\b(?:add|also|too|as well|bhi|saath|sath)\b|भी|साथ")


def turns_down_the_dish(text: str) -> bool:
    """ "Not this one" or "something else", with one dish in the cart. The next choice takes its place."""
    low = text.lower().replace("’", "'")
    return bool(_NOT_THIS.search(low)) and not _AS_WELL.search(low)


def instead_of(text: str, dish: str) -> str | None:
    """What to show after "not this one": more like it. After "something else": anything. None if they
    also said what they want, because then a model has to read it."""
    low = text.lower().replace("’", "'")
    wish = query.parse(text)
    rest = set(food_words(_NOT_THIS.sub(" ", low)).split()) - _PICK_FILLER - _AROUND_IT
    if not turns_down_the_dish(text) or rest - set("hmm hm nah not na nope actually show".split()):
        return None
    if wish.spicy or wish.mild or wish.max_price or wish.veg or wish.avoid:
        return None
    return "" if re.search(r"\belse\b|different|kuch|koi|कुछ|कोई", low) else dish


def wish_after_removing(text: str) -> str:
    """ "Remove this and get me vada pav" has a second half. Some models carry out only the first."""
    if not wants_to_replace(text):
        return ""
    halves = re.split(r"\b(?:and|aur|then|phir)\b|और|,", text.lower())
    return food_words(halves[-1]) if len(halves) > 1 and not wants_to_replace(halves[-1]) else ""


_BEST_RATED = re.compile(
    r"\b(?:highest|best|top)[\s-]*(?:rated|rating)?\b.*\brestaurants?\b|\brestaurants?\b.*\b(?:highest|best|top)\b"
    r"|\bsabse (?:accha|acha|best)\b.*\brestaurant\b|सबसे अच्छा रेस्टोरेंट"
)


def asks_for_the_best_restaurant(text: str) -> bool:
    """Only the plain question. "Best rated restaurant for biryani" names food, so it is a search."""
    chatter = "which what is are rated rating highest city around here all s one kaunsa sa restaurant".split()
    rest = set(food_words(text).split()) - set(chatter)
    return bool(_BEST_RATED.search(text.lower())) and not rest


_OTHERS = re.compile(
    r"(?:(?:show|give|get) me |can i see )?(?:something|anything|some(?:thing)? other|other|others|different)"
    r"(?: (?:else|dishes|options|ones?|different))*(?: please)?"
    r"|(?:kuch|koi) (?:aur|dusra|doosra)(?: (?:dish )?(?:dikhao|dikha do|batao))?|aur dikhao|कुछ और(?: दिखाओ)?"
)


def wants_others(text: str) -> bool:
    """ "Show me something else", with dishes on screen. "Something" alone says nothing."""
    said = text.strip().lower().rstrip(".!?")
    return said not in ("something", "anything") and bool(_OTHERS.fullmatch(said))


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


_ANY_OF_THESE = re.compile(r"\b(?:the closest|any (?:one )?of (?:these|those|them)|whichever)\b")
_AROUND_IT = set("closest these those them whichever of one dish dishes you have is it fine works".split())


def takes_the_closest(text: str, options: list[dict]) -> dict | None:
    """ "Get 10 of the closest paneer dish you have" is the first dish on screen, ten times. None if the
    message names other food, a limit or a question."""
    wish = query.parse(text)
    if not options or not _ANY_OF_THESE.search(text.lower()) or "?" in text or wish.max_price:
        return None
    here = set().union(*(query.tokens(o["name"]) for o in options))
    counted = [int(n) for n in re.findall(r"\b\d{1,2}\b", text)]
    rest = (
        query.tokens(food_words(text))
        - here
        - query.tokens(" ".join(_AROUND_IT | _PICK_FILLER))
        - {str(n) for n in counted}
    )
    if rest or len(counted) > 1:
        return None
    return {"number": 1} | ({"quantity": counted[0]} if counted and counted[0] else {})


_HOLDS = re.compile(r"\b(?:have|has|having|contains?|in it|ok|okay|safe|fine|hai|hain|hota)\b|है|हैं|सुरक्षित")


def asks_about_a_label(text: str, dishes: list[dict]) -> tuple[list[dict], set[str]] | None:
    """ "Does this have nuts?" or "is the first one ok, I can't have milk?": which dishes, which foods."""
    low = text.lower()
    named = [d for d in dishes if d["name"].partition(" (")[0].lower() in low]
    for dish in named:
        low = low.replace(dish["name"].partition(" (")[0].lower(), " ")
    counted = {_NUMBER[w] for w in re.findall(r"\w+", low) if w in _NUMBER}
    about = (
        named or [d for d in dishes if d.get("number") in counted] or (dishes if _THIS.search(low) else [])
    )
    allergens = query.allergens_named(low)
    if "?" not in text or not about or not allergens or not _HOLDS.search(low):
        return None
    return about, allergens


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

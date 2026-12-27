"""Decides, in code, whether the user just approved the order they were shown.

The model never sees a confirmation id and has no place_order tool. When a preview is on screen and the
user's very next message is a clear yes, our code places the order. Anything else goes to the model.
"""

import re

# Phrases first: "do" is English for "do" but Hindi for "two", so it only counts inside a known phrase.
_YES_PHRASES = (
    "go ahead", "do it", "place it", "place the order", "place my order", "place order", "order it",
    "order now", "book it", "kar do", "kardo", "kar dijiye", "kar dijie", "kar de", "de do", "bhej do",
    "mangwa do", "theek hai", "thik hai", "looks good", "sounds good", "all good",
    "कर दो", "कर दीजिए", "ठीक है", "भेज दो", "मंगवा दो",
    "कर दें", "कर दे", "मँगवा दो",
    "karde", "kardey", "kardena", "kar dena", "kr do", "krdo", "kr de", "krde", "bhej de", "bhejdo",
    "laga do", "laga de", "lagado", "lagade", "manga do", "manga de", "mangwa de", "mangva do", "mangva de",
    "book karo",    "order karo", "order karna", "लगा दो", "लगा दे", "मंगा दो", "मँगा दो", "ऑर्डर करो",
)  # fmt: skip
_YES_WORDS = set(
    "yes yeah yep yup yess ya y ok okay okk sure confirm confirmed proceed done absolutely definitely "
    "ha haan haa han haanji hanji bilkul chalega sahi हाँ हां हा यस येस ओके ओक बिल्कुल बिलकुल".split()
)
_POLITE = set(
    "please pls plz thanks thank you ji जी genie bhai bhaiya yaar bro now and it this that the my order "
    "arre arey arhe chalo chal to toh fir phir ab abhi isko ise ye yeh hi na भाई यार अब इसे इसको चलो फिर तो "
    "ऑर्डर आर्डर ऑडर आडर ओडर ओर्डर प्लीज".split()  # "order", also the ways Whisper misspells it
)


# Said alone while a bill is on screen, "order" is an instruction. "My order" or "order?" is not.
_ORDER_NOW = set("order ऑर्डर आर्डर please pls plz now it this bhai yaar ji genie karo प्लीज".split())
_LAUGH = re.compile(r"\bha\s+ha\b")

_CLAIM = re.compile(
    r"\border(?:\s+(?:is|has been|was|now))*\s+(?:placed|confirmed)\b|\bplaced (?:your|the) order\b"
    r"|\border\s+(?:(?:place|confirm|pakka|done|book)\s+)?"
    r"(?:ho gaya|ho gayi|ho chuka|kar diya|lag gaya|hai)\b"
    r"|ऑर्डर (?:हो गया|कर दिया|कन्फर्म|पक्का)"
    r"|\bon (?:the|its|their|your) way\b|\bbeing (?:cooked|prepared|delivered)\b"
    r"|\braste (?:mein|me) (?:hai|hain)\b|रास्ते में (?:है|हैं)",
    re.IGNORECASE,
)
_NOT = re.compile(r"\b(?:not|n't|once|before|after|when|if|until|nahi|yet)\b|n't", re.IGNORECASE)


_DID = re.compile(
    r"\bi(?:'ve| have)?(?: just| now)? (?:added|swapped|removed|replaced|changed|updated|cancelled|put)\b"
    r"|\b(?:add|remove|change) ho (?:gaya|gayi|chuka)\b"
    r"|\b(?:add kar diya|jod diya|hata diya|badal diya)\b|(?:जोड़|हटा|बदल) दिया",
    re.IGNORECASE,
)
_WILL = re.compile(
    r"^\W*(?:ok\w*\W+|sure\W+)?(?:i'll|i will|let me)(?: just)? "
    r"(?:check|look|find|add|get|see|remove|swap|change|empty)\b",
    re.I,
)


_LEVEL = re.compile(
    r"(?:level|spice|spicy|teekha|लेवल|स्तर)\s*(?:level|लेवल)?\s*(?:is|of|:|=)?\s*([0-5])\b"
    r"(?!\s*(?:dish|option|x\b))"
    r"|\b([0-5])\s*(?:/|out of|of|mein se|में से)\s*5\b",
    re.IGNORECASE,
)
_HOTTER = re.compile(
    r"\b(?:spicier|hotter|more (?:spicy|heat)|(?:zyada|aur) (?:bhi )?(?:spicy|teekh\w*|tikh\w*))\b"
    r"|(?:ज़्यादा|ज्यादा|और) (?:भी )?तीख",
    re.IGNORECASE,
)
_NONE = re.compile(r"\b(?:no|not|none|nothing|nahi|nahin|nhi)\b|n't\b|नहीं", re.IGNORECASE)
# Restaurants cook a dish as listed, so nobody can add chilli to it.
_EXTRAS = re.compile(
    r"\bextra (?:chil|spic|mirch|masala|cheese|sauce|butter)|\bcustomi[sz]"
    r"|\bmake it (?:hotter|spicier|milder)"
    r"|एक्स्ट्रा (?:मिर्च|मसाला|चीज़)",
    re.IGNORECASE,
)
# Our data labels ingredients, not kitchens, so nobody may promise that a dish is free of something.
_FREE_OF = re.compile(
    r"\b(?:nut|peanut|dairy|milk|gluten|egg|soy|shellfish|allergen)s?[- ]free\b|\bfree (?:of|from)\b"
    r"|\b(?:no|zero) allerg|\bbina \w+ (?:ke|ka|ki|wal\w+) (?:hai|hain)\b|\ballergy nahi hog"
    r"|कोई (?:एलर्जी|अलर्जी)|बिना \S+ (?:के|का|की|वाले|वाला) (?:है|हैं)",
    re.IGNORECASE,
)
_MONEY = re.compile(r"₹\s?([\d,]+)|\b([\d,]+)\s*(?:rupees?|rupaye|रुपये|रुपए)")


def is_untrue(text: str, facts: str, levels: set[int], hotter: bool = False, bill: bool = True) -> bool:
    """True if a sentence about food goes against the facts. `levels` are the spice levels really on offer.
    `hotter` says that this turn found something hotter. It cannot catch every mistake, only the ones that
    change what people order: spice, price, and changes to a dish that nobody can make."""
    if _FREE_OF.search(text):
        return True
    numbers = set(re.findall(r"\d+", facts))
    if any((a or b).replace(",", "").strip() not in numbers for a, b in _MONEY.findall(text)):
        return True
    for sentence in re.split(r"[.!?\n।]+", text.replace("’", "'")):
        none = bool(_NONE.search(sentence))
        said = {int(a or b) for a, b in _LEVEL.findall(sentence)}
        if not none and (_EXTRAS.search(sentence) or said - levels):
            return True
        if _HOTTER.search(sentence) and 5 not in levels and (none or (bill and not hotter)):
            return True
    return False


_ORDER_WORDS = re.compile(
    r"\b(?:order|confirm|place|go ahead|yes|haan|book|lock)|ऑर्डर|कन्फर्म|पक्का|हाँ", re.IGNORECASE
)


def asks_to_confirm(text: str) -> bool:
    """A yes to a bill places the order, so the last question has to be about ordering. "Do you like it?" is
    a different question."""
    questions = re.findall(r"[^.!?।\n]*\?", text)
    return bool(questions) and text.rstrip().endswith("?") and bool(_ORDER_WORDS.search(questions[-1]))


def claims_action(text: str) -> bool:
    """True if words alone say something was done, or is about to be. Then the model must really do it."""
    text = text.replace("’", "'")
    return bool(_DID.search(text)) or any(_WILL.search(s) for s in re.split(r"[.!?\n।]+", text))


def offers_new_cart(text: str) -> bool:
    """Only code may ask this, because a yes to it must really start one."""
    return bool(re.search(r"\b(?:new|naya|start a) cart\b|नया कार्ट", text, re.IGNORECASE))


def claims_order_placed(text: str) -> bool:
    """True if a sentence says the order went through. Used to correct the model when it did not."""
    return any(_CLAIM.search(s) and not _NOT.search(s) for s in re.split(r"[.!?\n।]+", text))


def is_clear_yes(text: str) -> bool:
    """True only if the whole message is agreement. "yes but make it three" is a change, not a yes."""
    rest = " ".join(re.findall(r"[\w\u0900-\u097F]+", text.lower()))
    if _LAUGH.search(rest):
        return False
    alone = set(rest.split())
    agreed = "?" not in text and alone <= _ORDER_NOW and bool(alone & {"order", "ऑर्डर", "आर्डर"})
    for phrase in _YES_PHRASES:
        rest, count = re.subn(rf"(?<!\S){re.escape(phrase)}(?!\S)", " ", rest)
        agreed = agreed or count > 0
    words = rest.split()
    if any(w not in _YES_WORDS and w not in _POLITE for w in words):
        return False
    return agreed or any(w in _YES_WORDS for w in words)


def asks_to_order(text: str) -> bool:
    """ "Order it" with no bill on screen: show the bill. A plain "yes" may answer something else."""
    return is_clear_yes(text) and bool(re.search(r"\b(?:order|place|book)\b|ऑर्डर|आर्डर", text.lower()))

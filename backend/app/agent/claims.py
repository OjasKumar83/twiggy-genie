"""Checks the model's own words, so that Genie never says something that is not so.

A model may word a reply, but only code decides what happened. Words that fail a check are not shown: a fixed
sentence takes their place, or the model has to try again.
"""

import re

from app.domain import query

# --- saying that something was done ---

_CLAIM = re.compile(
    r"\border(?:\s+(?:is|has been|was|now))*\s+(?:placed|confirmed)\b|\bplaced (?:your|the) order\b"
    r"|\border\s+(?:(?:place|confirm|pakka|done|book)\s+)?"
    r"(?:ho gaya|ho gayi|ho chuka|kar diya|kar di(?= (?:hai|gay))|lag gaya|hai)\b"
    r"|ऑर्डर (?:हो गया|कर दिया|कर दी (?:है|गई|गयी)|कन्फर्म|पक्का)"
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
    r"(?:check|look|find|add|get|see|remove|swap|change|empty|clear|order|place)\b",
    re.IGNORECASE,
)

# --- saying something about the food ---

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
    r"|\b\w+ ke bina (?:ban|hai|hain)|\S+ के बिना (?:बन|है|हैं)"
    r"|कोई (?:एलर्जी|अलर्जी)|बिना \S+ (?:के|का|की|वाले|वाला) (?:है|हैं)",
    re.IGNORECASE,
)
_MONEY = re.compile(r"₹\s?([\d,]+)|\b([\d,]+)\s*(?:rupees?|rupaye|रुपये|रुपए)")

# --- questions that a yes would answer ---

_ORDER_WORDS = re.compile(
    r"\b(?:order|confirm|place|go ahead|yes|haan|book|lock)|ऑर्डर|कन्फर्म|पक्का|हाँ", re.IGNORECASE
)
_NEW_CART = re.compile(r"\b(?:new|naya|start a) cart\b|नया कार्ट", re.IGNORECASE)


_WHICH = re.compile(r"\b(?:which|what|kaun|kaunsa|kya kha)|कौन|क्या खा", re.IGNORECASE)


_ABOUT_ALLERGY = re.compile(r"allerg|intoleran|safe|contain|एलर्जी|सुरक्षित")
_UNSAFE = re.compile(
    r"(?<!not )(?<!n't )\b(?:contains?|containing|includes?|made with)\b"
    r"|\b(?:not|isn't|aren't|never) (?:safe|suitable|okay|ok|fine)\b|\bunsafe\b"
)
_SAFE = re.compile(r"\b(?:safe|suitable|okay|ok|fine|good|no|free|without)\b")


def _sentences(text: str) -> list[str]:
    return re.split(r"[.!?\n।]+", _plain(text))


def _plain(text: str) -> str:
    """Models like curly quotes and special hyphens. "Dairy‑free" must not get through because of one."""
    return re.sub(
        "[\u2010-\u2015\u00ad]", "-", text.replace("’", "'").replace("\u00a0", " ").replace("\u202f", " ")
    )


def calls_it_safe(text: str, dishes: list[dict]) -> bool:
    """True if a dish is called fine for an allergy that is on its label. "It contains nuts" is honest."""
    names = {d["name"].partition(" (")[0].lower(): set(d.get("allergens") or []) for d in dishes}
    for said in _sentences(text.lower()):
        sentence, named = said, [name for name in names if name in said]
        labels = set().union(*(names[name] for name in named or names))
        for name in named:  # the prawns in "prawn curry" are not the allergy
            sentence = sentence.replace(name, " ")
        rest = _UNSAFE.sub(" ", sentence)
        honest = rest != sentence and not _SAFE.search(rest)
        if _ABOUT_ALLERGY.search(sentence) and not honest and query.allergens_named(sentence) & labels:
            return True
    return False


def mentions_a_bill(text: str) -> bool:
    return bool(re.search(r"\bbill\b|बिल", text, re.IGNORECASE))


def claims_order_placed(text: str) -> bool:
    """True if a sentence says the order went through. Used to correct the model when it did not."""
    return any(_CLAIM.search(s) and not _NOT.search(s) for s in _sentences(text))


def claims_action(text: str) -> bool:
    """True if words alone say something was done, or is about to be. Then the model must really do it."""
    return any(_DID.search(s) or _WILL.search(s) for s in _sentences(text))


def _numbers(text: str) -> set[int]:
    return {int(n) for n in re.findall(r"\d+", re.sub(r"(?<=\d),(?=\d)", "", text))}


def is_untrue(text: str, facts: str, levels: set[int], hotter: bool = False, bill: bool = True) -> bool:
    """True if a sentence about food goes against the facts. `levels` are the spice levels really on offer.
    `hotter` says that this turn found something hotter. It cannot catch every mistake, only the ones that
    change what people order: spice, price, and changes to a dish that nobody can make."""
    if _FREE_OF.search(_plain(text)):
        return True
    if _numbers(text) - _numbers(facts):  # a price, a time or a count nobody gave it
        return True
    for sentence in _sentences(text):
        none = bool(_NONE.search(sentence))
        said = {int(a or b) for a, b in _LEVEL.findall(sentence)}
        if not none and (_EXTRAS.search(sentence) or said - levels):
            return True
        if _HOTTER.search(sentence) and 5 not in levels and (none or (bill and not hotter)):
            return True
    return False


def asks_to_confirm(text: str) -> bool:
    """A yes to a bill places the order, so the last question has to be about ordering. "Do you like it?" is
    a different question."""
    questions = re.findall(r"[^.!?।\n]*\?", text)
    return bool(questions) and text.rstrip().endswith("?") and _is_about_the_order(questions[-1])


def _is_about_the_order(question: str) -> bool:
    return bool(_ORDER_WORDS.search(question)) and not _WHICH.search(question)


def only_questions(text: str, about_the_order: bool) -> str:
    """Leaves out questions that do not belong. Next to a bill, "which dish would you like?" is confusing.
    Next to a few dishes, "shall I order it?" is, because nothing is chosen yet."""
    parts = re.findall(r"[^!?।\n.]*(?:\.(?=\d)[^!?।\n.]*)*[.!?।\n]*\s*", text)
    kept = [p for p in parts if "?" not in p or _is_about_the_order(p) == about_the_order]
    return "".join(kept).strip()


def offers_new_cart(text: str) -> bool:
    """Only code may ask this, because a yes to it must really start one."""
    return bool(_NEW_CART.search(text))

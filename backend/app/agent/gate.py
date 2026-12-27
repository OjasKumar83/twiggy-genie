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
)  # fmt: skip
_YES_WORDS = set(
    "yes yeah yep yup yess ya y ok okay okk sure confirm confirmed proceed done absolutely definitely "
    "haan haa han haanji hanji bilkul chalega sahi हाँ हां हा यस येस ओके ओक बिल्कुल बिलकुल".split()
)
_POLITE = set(
    "please pls plz thanks thank you ji जी genie bhai yaar now and it this that the my order "
    "ऑर्डर आर्डर ऑडर आडर ओडर ओर्डर प्लीज".split()  # "order", also the ways Whisper misspells it
)


_CLAIM = re.compile(
    r"\border(?:\s+(?:is|has been|was|now))*\s+(?:placed|confirmed)\b|\bplaced (?:your|the) order\b"
    r"|\border\s+(?:ho gaya|place ho gaya|kar diya|place kar diya)\b"
    r"|\bon (?:the|its|their|your) way\b|\bbeing (?:cooked|prepared|delivered)\b"
    r"|\braste (?:mein|me) (?:hai|hain)\b|रास्ते में (?:है|हैं)",
    re.IGNORECASE,
)
_NOT = re.compile(r"\b(?:not|n't|once|before|after|when|if|until|nahi|yet)\b|n't", re.IGNORECASE)


_DID = re.compile(
    r"\bi(?:'ve| have)?(?: just| now)? (?:added|swapped|removed|replaced|changed|updated|cancelled|put)\b"
    r"|\b(?:add kar diya|jod diya|hata diya|badal diya)\b|(?:जोड़|हटा|बदल) दिया",
    re.IGNORECASE,
)
_WILL = re.compile(
    r"^\W*(?:ok\w*\W+|sure\W+)?(?:i'll|i will|let me)(?: just)? (?:check|look|find|add|get|see)\b", re.I
)


def claims_action(text: str) -> bool:
    """True if words alone say something was done, or is about to be. Then the model must really do it."""
    text = text.replace("’", "'")
    return bool(_DID.search(text)) or any(_WILL.search(s) for s in re.split(r"[.!?\n।]+", text))


def claims_order_placed(text: str) -> bool:
    """True if a sentence says the order went through. Used to correct the model when it did not."""
    return any(_CLAIM.search(s) and not _NOT.search(s) for s in re.split(r"[.!?\n।]+", text))


def is_clear_yes(text: str) -> bool:
    """True only if the whole message is agreement. "yes but make it three" is a change, not a yes."""
    rest = " ".join(re.findall(r"[\w\u0900-\u097F]+", text.lower()))
    agreed = False
    for phrase in _YES_PHRASES:
        rest, count = re.subn(rf"(?<!\S){re.escape(phrase)}(?!\S)", " ", rest)
        agreed = agreed or count > 0
    words = rest.split()
    if any(w not in _YES_WORDS and w not in _POLITE for w in words):
        return False
    return agreed or any(w in _YES_WORDS for w in words)

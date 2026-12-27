"""Decides, in code, whether the user just approved or refused the order they were shown.

The model never sees a confirmation id and has no place_order tool. When a preview is on screen and the
user's very next message is a clear yes, our code places the order. A clear no withdraws the bill, so that a
later "yes" cannot order it. Anything else goes to the model.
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
    "book karo", "order karo", "order karna", "लगा दो", "लगा दे", "मंगा दो", "मँगा दो", "ऑर्डर करो",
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
# A no may only stand next to words that do not add a wish of their own.
_NO_WORDS = set(
    "no nope nah na naa not dont cancel stop wait nevermind never forget leave none skip nahi nahin nhi mat "
    "ruko ruk rehne नहीं नही ना मत रुको रुक रहने कैंसल कैंसिल".split()
)
_WITH_NO = set(
    "i im thats too much it this that these those them the my order bill cart please pls thanks thank you "
    "now yet want do "
    "of any a to genie bhai yaar ji sorry oh ok okay actually just hold on mind changed sec second "
    "minute place moment for me chahiye karo kar kardo karna karni kare de jao jaao dijiye abhi ye yeh isko "
    "ise hai "
    "ऑर्डर आर्डर चाहिए करो कर दो जाओ अभी ये यह इसे भाई प्लीज है करना".split()
)
_NOT_CANCEL = re.compile(r"\b(?:dont|not|mat|nahi)\s+cancel\b|\bcancel\s+(?:mat|nahi)\b")
_NO_PHRASES = {"hold on", "changed my mind", "i changed my mind", "hang on", "one second", "one minute"}
_LAUGH = re.compile(r"\bha\s+ha\b")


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


def is_clear_no(text: str) -> bool:
    """True only if the whole message turns down what is on screen. "No, make it two" is a change."""
    low = re.sub(r"['’]", "", text.lower()).replace("do not", "dont")
    words = re.findall(r"[\w\u0900-\u097F]+", low)
    said = " ".join(words)
    if said in _NO_PHRASES:
        return True
    if is_clear_yes(text) or _NOT_CANCEL.search(said):
        return False
    return bool(set(words) & _NO_WORDS) and all(w in _NO_WORDS or w in _WITH_NO for w in words)


def asks_to_order(text: str) -> bool:
    """ "Order it" with no bill on screen: show the bill. A plain "yes" may answer something else."""
    return is_clear_yes(text) and bool(re.search(r"\b(?:order|place|book)\b|ऑर्डर|आर्डर", text.lower()))

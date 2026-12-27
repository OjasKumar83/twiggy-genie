"""Turns a short recording into text with free Whisper models: the best-ranked one that is free goes first.

Whisper invents words when nobody speaks, and is sure of them. The website sends only recordings in which it
heard a voice, and `clean` drops what still slips through. A made-up "yes" must never reach the order step.
"""

import base64
import logging
import re
import time
from functools import lru_cache

import httpx2

from app.agent import llm
from app.agent.router import Model, Router
from app.config import get_settings

log = logging.getLogger(__name__)
# Our share of each free account. Cloudflare's daily allowance also feeds Genie's main model.
PER_MINUTE, PER_DAY = 18, {"groq": 100, "cloudflare": 300}
ONE_TRY_SECONDS, GIVE_UP_SECONDS = 8, 14
FORMATS = {
    "audio/webm": "webm",  # Chrome, Edge, Brave
    "audio/ogg": "ogg",  # Firefox
    "audio/mp4": "mp4",  # Safari
    "audio/wav": "wav",
}
# Spells dish names the way our menus do. Whisper writes in the language of its hint: with the English one it
# turned Hindi into English. No hint may contain a yes, because Whisper can repeat it when nobody speaks.
HINTS = {
    "en": "Food order: masala dosa, paneer tikka, veg biryani, gulab jamun, chole bhature, idli, ₹300.",
    "hi": "Mujhe masala dosa, butter naan, paneer tikka, veg biryani, gulab jamun khana hai, ₹300 ke andar.",
}

_PHANTOM = re.compile(
    r"altyaz|subtitle|caption(?:s|ed) by|thank(?:s| you) for watching|subscribe|amara\.org|www\."
    r"|सब्सक्राइब|सबटाइटल|उपशीर्षक|देखने के लिए (?:धन्यवाद|शुक्रिया)"
    r"|food order:|dosa, (?:butter naan|paneer tikka), |डोसा, बटर नान, ",
    re.IGNORECASE,
)
# Words Whisper often gets wrong in Hindi, found with recordings. The second one matters for allergies.
_MISHEARD = {
    re.compile(rf"(?<!\S)(?:{wrong})(?![\u0900-\u097F])"): right
    for wrong, right in {
        "काट में": "कार्ट में",
        "मु[ंँ]?[गख]फली|मू[ंँ]?खफली|मूगफली": "मूंगफली",
        "आलर्जी|अलर्जी|ऐलर्जी": "एलर्जी",
        "आडर|ओडर|ओर्डर|ऑडर|आर्डर": "ऑर्डर",
        "बटन ?(?:आन|ऑन|नान)|बटनान|बटना नाट": "बटर नान",
        "टिका": "टिक्का",
        "पूर वेज": "प्योर वेज",
    }.items()
}
_OTHER_SCRIPT = re.compile(r"[^\W\d_a-zA-Zéèñ\u0900-\u097F]")


class SpeechError(Exception):
    """No model could listen right now."""


@lru_cache
def get_router(language: str) -> Router:
    settings = get_settings()
    models = []
    for provider, name in settings.ranked_speech_models[language]:
        p = settings.llm[provider]
        if p.key:
            share = PER_DAY.get(provider, 100)
            per_day = min(p.per_day or share, share)
            models.append(Model(provider, name, p.url, p.key, PER_MINUTE, per_day, f"{provider}:{name}", {}))
    return Router(models)


def clean(text: str) -> str:
    """What was said, or nothing if Whisper made it up."""
    text = " ".join(text.split())
    if _PHANTOM.search(text) or _OTHER_SCRIPT.search(text):
        return ""
    for wrong, right in _MISHEARD.items():
        text = wrong.sub(right, text)
    return text[:1000]


def hint(model: Model, language: str) -> str:
    """The smaller "turbo" models hear Hindi better without one."""
    return "" if language == "hi" and "turbo" in model.name else HINTS[language]


async def _ask(model: Model, clip: bytes, kind: str, language: str, seconds: float) -> str:
    headers = {"Authorization": f"Bearer {model.key}"}
    if model.provider == "cloudflare":
        response = await llm.client().post(
            f"{model.url.removesuffix('/v1')}/run/{model.name}",
            headers=headers,
            json={
                "audio": base64.b64encode(clip).decode(),
                "language": language,
                "initial_prompt": hint(model, language),
            },
            timeout=seconds,
        )
        response.raise_for_status()
        return response.json()["result"]["text"]
    response = await llm.client().post(
        f"{model.url}/audio/transcriptions",
        headers=headers,
        files={"file": (f"clip.{FORMATS[kind]}", clip, kind)},
        data={
            "model": model.name,
            "language": language,
            "prompt": hint(model, language),
            "temperature": "0",
        },
        timeout=seconds,
    )
    response.raise_for_status()
    return response.json()["text"]


async def to_text(clip: bytes, kind: str, language: str) -> str:
    """The words in a recording, or "" if there were none."""
    router, tried, end = get_router(language), set(), time.monotonic() + GIVE_UP_SECONDS
    while (left := end - time.monotonic()) > 1:
        model = router.choose(tried, longest_queue=0)
        if model is None:
            break
        tried.add(model)
        router.start(model)
        try:
            text = await _ask(model, clip, kind, language, min(ONE_TRY_SECONDS, left))
        except httpx2.HTTPStatusError as error:
            log.warning("Speech model %s failed: %s", model.name, error.response.status_code)
            if error.response.status_code != 400:  # that is about this recording, not about the model
                router.failed(model, error.response)
        except (httpx2.HTTPError, KeyError, TypeError, ValueError) as error:
            log.warning("Speech model %s failed: %s", model.name, type(error).__name__)
            router.failed(model)
        else:
            router.worked(model)
            return clean(text)
    raise SpeechError

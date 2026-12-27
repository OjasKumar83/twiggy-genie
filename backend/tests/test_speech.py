"""Voice: which model listens, what is thrown away, and who may send a recording."""

import asyncio
import re

import httpx2
import pytest

from app.agent import gate, speech
from app.agent.router import Model, Router
from app.config import Settings
from tests.conftest import BASE, account

PROVIDERS = ("groq", "cloudflare")
WEBM = {"Content-Type": "audio/webm;codecs=opus"}


@pytest.fixture
def ears(monkeypatch):
    """Two models. `ears.says` maps a provider to its words, or to the error it gives."""

    async def ask(model, clip, kind, language, seconds):
        ears.asked.append((model.provider, clip, kind, language))
        words = ears.says[model.provider]
        if isinstance(words, Exception):
            raise words
        return words

    class ears:
        says = {"groq": "Order a dosa", "cloudflare": "Order a dosa, please"}
        asked: list = []

    names = ("groq", "cloudflare")
    chain = Router([Model(n, "whisper", "https://one.example", "key", 60_000, 0, n, {}) for n in names])
    monkeypatch.setattr(speech, "get_router", lambda language: chain)
    monkeypatch.setattr(speech, "_ask", ask)
    ears.asked = []
    return ears


def hear(clip=b"sound") -> str:
    return asyncio.run(speech.to_text(clip, "audio/webm", "en"))


def test_the_next_model_listens_when_the_first_is_full(ears):
    assert hear() == "Order a dosa"
    request = httpx2.Request("POST", "https://one.example")
    ears.says["groq"] = httpx2.HTTPStatusError("no", request=request, response=httpx2.Response(429))
    assert hear() == "Order a dosa, please"
    ears.asked.clear()
    assert hear() and [who for who, *_ in ears.asked] == ["cloudflare"]  # the full one is left alone
    ears.says["cloudflare"] = httpx2.ReadTimeout("slow")
    with pytest.raises(speech.SpeechError):
        hear()


@pytest.mark.parametrize(
    ("said", "kept"),
    [
        (" Order something spicy  under ₹300. ", "Order something spicy under ₹300."),
        ("कुछ मीठा खिलाओ, 150 के अंदर", "कुछ मीठा खिलाओ, 150 के अंदर"),
        ("Yes.", "Yes."),
        ("मुझे मुंखफली से allergy है", "मुझे मूंगफली से allergy है"),
        ("दो गुलाब जामुन काट में डाल दो", "दो गुलाब जामुन कार्ट में डाल दो"),
        ("यार एक पनीर टिका और दो बटन आन", "यार एक पनीर टिक्का और दो बटर नान"),
        ("Altyazı M.K.", ""),  # what Whisper really answered to three seconds of silence
        ("Thank you for watching!", ""),
        ("ご視聴ありがとうございました", ""),
        ("Food order: masala dosa, paneer tikka", ""),  # our own hint, repeated
        (speech.HINTS["hi"], ""),
        ("मुझे मसाला डोसा, बटर नान, पनीर टिक्का", ""),
        ("वीडियो देखने के लिए धन्यवाद", ""),
        ("मुझे कुछ spicy khana hai, under ₹300.", "मुझे कुछ spicy khana hai, under ₹300."),
        ("", ""),
    ],
)
def test_made_up_words_are_dropped(said, kept):
    assert speech.clean(said) == kept


def test_hindi_has_its_own_models_and_hint(monkeypatch):
    settings = Settings(_env_file=None, llm={n: {"url": "https://x.example", "key": "k"} for n in PROVIDERS})
    monkeypatch.setattr(speech, "get_settings", lambda: settings)
    english, hindi = (speech.get_router.__wrapped__(language).models for language in ("en", "hi"))
    assert "turbo" in english[0].name and "turbo" not in hindi[0].name
    assert speech.hint(english[0], "en").startswith("Food") and speech.hint(hindi[0], "hi").startswith(
        "Mujhe"
    )
    assert speech.hint(english[0], "hi") == ""
    assert not any(gate.is_clear_yes(part) for h in speech.HINTS.values() for part in re.split("[,.:]", h))


def test_a_recording_becomes_text(ears, user):
    user.post("/api/auth/signup", json=account()).raise_for_status()
    big = b"x" * 300_000  # larger than any other request may be
    answer = user.post("/api/chat/voice?language=hi", content=big, headers=WEBM)
    assert answer.json() == {"text": "Order a dosa"} and ears.asked == [("groq", big, "audio/webm", "hi")]
    assert user.post("/api/chat/voice", content=b"", headers=WEBM).json() == {"text": ""}
    assert user.post("/api/chat/voice", content=b"x" * 700_000, headers=WEBM).status_code == 413
    assert user.post("/api/chat/voice", json={}).status_code == 415
    assert httpx2.post(f"{BASE}/api/chat/voice", content=b"x", headers=WEBM).status_code == 401
    ears.says = dict.fromkeys(ears.says, httpx2.ReadTimeout("slow"))
    assert user.post("/api/chat/voice", content=b"x", headers=WEBM).json()["code"] == "VOICE_UNAVAILABLE"


def test_one_person_cannot_use_up_the_free_models(ears, user):
    user.post("/api/auth/signup", json=account()).raise_for_status()
    codes = [user.post("/api/chat/voice", content=b"x", headers=WEBM).status_code for _ in range(13)]
    assert codes == [200] * 12 + [429]

"""All runtime settings, read from the environment or backend/.env. .env.example explains each one."""

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Provider(BaseModel):
    """One place that hosts models. Set in .env as LLM__<NAME>__KEY, LLM__<NAME>__URL and so on."""

    model_config = ConfigDict(hide_input_in_errors=True, extra="forbid")

    url: str = ""
    key: str = Field("", repr=False)
    per_minute: int = Field(10, ge=1)
    per_day: int = Field(0, ge=0)  # 0 means no daily limit
    per_model: bool = False  # True if each model has its own limit, not the whole account
    options: dict[str, Any] = {}  # sent with each request; mostly the provider's switch for hidden reasoning

    @field_validator("options", mode="before")
    @classmethod
    def _from_text(cls, options: Any) -> Any:
        return json.loads(options) if isinstance(options, str) else options

    @field_validator("url")
    @classmethod
    def _no_slash_at_the_end(cls, url: str) -> str:
        return url.rstrip("/")


# Free limits read on 26 Dec 2026. Ours stay a little lower.
KNOWN_PROVIDERS: dict[str, dict] = {
    "nvidia": {
        "url": "https://integrate.api.nvidia.com/v1",
        "per_minute": 30,  # a burst can add 5 more, and the free tier stops at about 40
        "options": {"chat_template_kwargs": {"enable_thinking": False}},
    },
    "gemini": {
        "url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "per_minute": 10, "per_day": 450, "per_model": True,
        "options": {"reasoning_effort": "low"},  # newer Gemini models cannot turn it off completely
    },
    "groq": {
        "url": "https://api.groq.com/openai/v1",
        "per_minute": 3, "per_day": 100, "per_model": True,  # 8,000 tokens a minute is about 3 requests
        "options": {"reasoning_effort": "low"},
    },
    "cloudflare": {  # its url contains your account id, so it has no default
        "per_minute": 60, "per_day": 600,
        "options": {"chat_template_kwargs": {"enable_thinking": False}},
    },
    "sarvam": {
        "url": "https://api.sarvam.ai/v1",
        "per_minute": 50,
        "options": {"reasoning_effort": None},
    },
}  # fmt: skip


class Settings(BaseSettings):
    # Errors never show values: a missing setting must not print a key to the log.
    model_config = SettingsConfigDict(
        hide_input_in_errors=True, env_file=BACKEND_DIR / ".env", extra="ignore", env_nested_delimiter="__"
    )

    database_url: str

    # --- addresses ---
    public_base_url: str = "http://localhost:8000"
    api_prefix: str = "/api"
    mcp_path: str = "/mcp"
    mcp_internal_url: str = ""  # where Genie reaches our MCP server; empty means public_base_url + mcp_path
    website_url: str = ""  # used in links we give to people; empty means the first of CORS_ORIGINS
    docs_enabled: bool = True

    # --- who may call us from a browser ---
    cors_origins: str = "http://localhost:5173"
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"

    # --- sign-in ---
    jwt_secret: str = Field(min_length=32)
    session_days: int = Field(7, ge=1)
    mcp_token_days: int = Field(30, ge=1)
    eval_token_days: int = Field(60, ge=1)

    # --- limits against abuse ---
    signups_per_hour: int = 300  # from one address, which a whole college may share
    eval_tokens_per_hour: int = 5000  # from one address
    chat_messages_per_minute: int = 20  # from one user
    voice_clips_per_minute: int = 12  # from one user
    max_body_bytes: int = 65_536
    max_clip_bytes: int = 600_000  # 20 seconds of speech, also from Safari, which compresses less

    # --- ordering rules ---
    confirmation_ttl_seconds: int = 600
    high_value_threshold: int = 2000

    # --- models: any OpenAI-compatible provider ---
    llm: dict[str, Provider] = {}
    # Best first. "provider:model", under LLM_MODELS__1, LLM_MODELS__2 and so on.
    llm_models: dict[int, str] = {
        1: "nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b",
        2: "gemini:gemini-3.5-flash-lite",
        3: "nvidia:nvidia/nemotron-3.5-lightning-30b-a3b",
    }
    # These choose the wrong tool without hidden reasoning, so they keep it. Comma-separated.
    llm_thinking_models: str = "nvidia/nemotron-3.5-lightning-30b-a3b"
    # When every model is at its limit, a message waits this long at most. Then Genie answers without a model.
    llm_queue_seconds: float = Field(8, ge=0)
    # Turn speech into text, best first, with the same providers and keys. SPEECH_MODELS__1 and so on.
    # The full Whisper model hears Hindi and Hinglish much better than the faster "turbo".
    speech_models: dict[int, str] = {
        1: "groq:whisper-large-v3-turbo",
        2: "cloudflare:@cf/openai/whisper-large-v3-turbo",
        3: "groq:whisper-large-v3",
    }
    hindi_speech_models: dict[int, str] = {
        1: "groq:whisper-large-v3",
        2: "groq:whisper-large-v3-turbo",
        3: "cloudflare:@cf/openai/whisper-large-v3-turbo",
    }
    # Hidden reasoning for every model. Off by default: our code makes the careful choices.
    llm_thinking: bool = False

    @field_validator("llm", mode="before")
    @classmethod
    def _fill_in_known_providers(cls, given: dict) -> dict:
        """A known provider needs only a key. A new one needs a url and a key."""
        given = {k.lower(): {f: v for f, v in p.items() if v != ""} for k, p in given.items()}
        return {k: KNOWN_PROVIDERS.get(k, {}) | given.get(k, {}) for k in KNOWN_PROVIDERS | given}

    @field_validator("jwt_secret")
    @classmethod
    def _not_the_example(cls, secret: str) -> str:
        if "generate" in secret.lower() or len(set(secret)) < 10:
            raise ValueError("JWT_SECRET must be a long random string")
        return secret

    @field_validator("api_prefix", "mcp_path")
    @classmethod
    def _path(cls, path: str) -> str:
        return "/" + path.strip("/")

    @field_validator("public_base_url")
    @classmethod
    def _no_slash_at_the_end(cls, url: str) -> str:
        return url.rstrip("/")

    @model_validator(mode="after")
    def _safe_for_browsers(self) -> "Settings":
        for origin in self.allowed_origins:
            url = urlsplit(origin)
            if url.scheme not in ("http", "https") or not url.netloc or url.path or "*" in origin:
                raise ValueError("CORS_ORIGINS needs full addresses such as https://app.example.com, never *")
        if self.cookie_samesite == "none" and not self.cookie_secure:
            raise ValueError("COOKIE_SAMESITE=none works only when PUBLIC_BASE_URL starts with https")
        if self.api_prefix == self.mcp_path:
            raise ValueError("API_PREFIX and MCP_PATH must be different")
        return self

    @model_validator(mode="after")
    def _models_have_a_provider(self) -> "Settings":
        for provider, model in [*self.ranked_models, *sum(self.ranked_speech_models.values(), [])]:
            if provider not in self.llm or not model:
                raise ValueError(
                    f"LLM_MODELS or SPEECH_MODELS: '{provider}' is unknown, or the model is missing"
                )
            if self.llm[provider].key and not self.llm[provider].url:
                raise ValueError(f"LLM__{provider.upper()}__URL is missing")
        return self

    @property
    def ranked_models(self) -> list[tuple[str, str]]:
        return _ranked(self.llm_models)

    @property
    def ranked_speech_models(self) -> dict[str, list[tuple[str, str]]]:
        return {"en": _ranked(self.speech_models), "hi": _ranked(self.hindi_speech_models)}

    @property
    def thinking_models(self) -> set[str]:
        return {name.strip() for name in self.llm_thinking_models.split(",")}

    @property
    def allowed_origins(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]

    @property
    def cookie_secure(self) -> bool:
        return self.public_base_url.startswith("https://")

    @property
    def website(self) -> str:
        return (self.website_url or next(iter(self.allowed_origins), self.public_base_url)).rstrip("/")

    @property
    def mcp_url(self) -> str:
        return self.public_base_url + self.mcp_path


def _ranked(models: dict[int, str]) -> list[tuple[str, str]]:
    """(provider, model), best first."""
    listed = [text.strip() for _, text in sorted(models.items()) if text.strip()]
    return [(p.strip().lower(), m.strip()) for p, _, m in (text.partition(":") for text in listed)]


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]

"""All runtime settings, read from the environment or backend/.env. .env.example explains each one."""

from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # Errors never show values: a missing setting must not print a key to the log.
    model_config = SettingsConfigDict(
        hide_input_in_errors=True, env_file=BACKEND_DIR / ".env", extra="ignore"
    )

    database_url: str

    # --- addresses ---
    public_base_url: str = "http://localhost:8000"
    api_prefix: str = "/api"
    mcp_path: str = "/mcp"
    mcp_internal_url: str = ""  # where Genie reaches our MCP server; empty means public_base_url + mcp_path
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
    signups_per_hour: int = 60  # from one address
    eval_tokens_per_hour: int = 2000  # from one address
    chat_messages_per_minute: int = 20  # from one user
    max_body_bytes: int = 65_536

    # --- ordering rules ---
    confirmation_ttl_seconds: int = 600
    high_value_threshold: int = 2000

    # --- models: any OpenAI-compatible provider ---
    llm_base_url: str = "https://integrate.api.nvidia.com/v1"
    llm_api_key: str = ""
    llm_model: str = "nvidia/nemotron-3.5-super-vl-120b-a12b"
    # Steady rate. A burst can add 5 more in the first minute, and NVIDIA's free tier stops at about 40.
    llm_requests_per_minute: int = Field(30, ge=1)
    # A second model at the same provider.
    llm_fallback_model: str = "nvidia/nemotron-3.5-lightning-30b-a3b"
    # Another provider, for when the first one is down. Used only if it has a key.
    llm_backup_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai"
    llm_backup_api_key: str = ""
    llm_backup_model: str = "gemini-3.5-flash-lite"
    llm_backup_requests_per_minute: int = Field(10, ge=1)
    # Hidden reasoning before each reply. Off by default: our code makes the careful choices.
    llm_thinking: bool = False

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

    @field_validator("public_base_url", "llm_base_url", "llm_backup_base_url")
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

    @property
    def allowed_origins(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]

    @property
    def cookie_secure(self) -> bool:
        return self.public_base_url.startswith("https://")

    @property
    def mcp_url(self) -> str:
        return self.public_base_url + self.mcp_path


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]

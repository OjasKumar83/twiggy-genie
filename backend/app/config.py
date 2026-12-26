"""All runtime settings, read from the environment or backend/.env."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        hide_input_in_errors=True, env_file=BACKEND_DIR / ".env", extra="ignore"
    )

    database_url: str
    jwt_secret: str
    public_base_url: str = "http://localhost:8000"

    confirmation_ttl_seconds: int = 600
    high_value_threshold: int = 2000

    # Where Genie reaches our own MCP server. Empty means public_base_url + /mcp.
    mcp_internal_url: str = ""

    # Any OpenAI-compatible provider. The fallback may be another model or another provider.
    llm_base_url: str = "https://integrate.api.nvidia.com/v1"
    llm_api_key: str = ""
    llm_model: str = "nvidia/nemotron-3.5-super-vl-120b-a12b"
    llm_fallback_model: str = "nvidia/nemotron-3.5-lightning-30b-a3b"
    llm_fallback_base_url: str = ""
    llm_fallback_api_key: str = ""
    # Steady rate. A burst can add 5 more in the first minute, and NVIDIA's free tier stops at about 40.
    llm_requests_per_minute: int = 30
    # Hidden reasoning before each reply. Off by default: our code makes the careful choices.
    llm_thinking: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]

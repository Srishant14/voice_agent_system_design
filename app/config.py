"""Centralized application settings loaded from `.env`.

WHY THIS FILE EXISTS:
A beginner mistake is calling `os.getenv(...)` in 10 different files.
Putting configuration in one Pydantic `BaseSettings` class gives us:
1. Automatic `.env` loading and type validation on startup.
2. `SecretStr` protection so keys are masked (`**********`) in logs/tracebacks.
3. One reusable `require_secret()` helper shared by FastAPI and CLI scripts.
"""

from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class MissingSecretError(RuntimeError):
    """Raised when a required API key is absent or still holds a placeholder."""


class Settings(BaseSettings):
    """Runtime settings for Milestone 1 (Gnani Speech + SubQ LLM only)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",  # Ignore future M3/M7 keys (e.g., GEMINI_API_KEY) in M1.
    )

    app_env: str = "development"
    request_timeout_s: float = 30.0

    # --- Secrets (masked automatically by SecretStr; never expose to frontend) ---
    gnani_api_key: SecretStr | None = None
    subq_api_key: SecretStr | None = None

    # --- Gnani Vachana Speech Settings ---
    gnani_base_url: str = "https://api.vachana.ai"
    gnani_stt_model: str = "prisma-v3.0"
    gnani_tts_model: str = "timbre-v3.0"
    gnani_tts_voice: str = "Shivani"
    default_language: str = "indic-auto"

    # --- SubQ LLM Settings (OpenAI-compatible endpoint) ---
    subq_base_url: str = "https://api.subq.ai/v1"
    subq_model: str = "subq-savant-1.4"
    # SubQ Savant has always-on reasoning: "low" minimizes voice latency.
    subq_reasoning_effort: str = "low"

    def require_secret(self, field_name: str, env_name: str) -> str:
        """Return a configured secret value or raise `MissingSecretError`."""
        secret: SecretStr | None = getattr(self, field_name, None)
        value = secret.get_secret_value().strip() if secret else ""
        if not value or "replace_with" in value:
            raise MissingSecretError(
                f"{env_name} is not set in local .env. Copy .env.example to .env first."
            )
        return value

    def public_summary(self) -> dict[str, object]:
        """Return safe, non-secret metadata for UI and `/api/v1/capabilities`."""
        return {
            "milestone": "M1 (Basic Turn-Based Voice Loop)",
            "domain": "SwasthyaDesk Clinic & Test-Prep Voice Desk",
            "gnani_configured": bool(
                self.gnani_api_key and self.gnani_api_key.get_secret_value().strip()
            ),
            "subq_configured": bool(
                self.subq_api_key and self.subq_api_key.get_secret_value().strip()
            ),
            "stt_model": self.gnani_stt_model,
            "tts_model": self.gnani_tts_model,
            "tts_voice": self.gnani_tts_voice,
            "llm_provider": "SubQ",
            "llm_model": self.subq_model,
            "reasoning_effort": self.subq_reasoning_effort,
            "default_language": self.default_language,
        }


@lru_cache
def get_settings() -> Settings:
    """Cache settings once per process so `.env` is not re-read on every audio turn."""
    return Settings()

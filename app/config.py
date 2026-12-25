"""Environment configuration for ProjectProof."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()

DEFAULT_BASE_URL = "https://api.tokenfactory.nebius.com/v1"
DEFAULT_MODEL = "meta-llama/Meta-Llama-3.1-70B-Instruct"
DEFAULT_TIMEOUT_SECONDS = 45.0

_PLACEHOLDER_KEYS = {
    "",
    "your-api-key",
    "your_api_key_here",
    "your_nebius_api_key",
    "changeme",
    "replace-me",
}


def _parse_bool(value: str | None) -> bool:
    if value is None:
        return False
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    """Runtime settings read from environment variables."""

    api_key: str
    base_url: str
    model: str
    timeout_seconds: float
    force_demo_mode: bool

    @property
    def ai_configured(self) -> bool:
        return bool(self.api_key and self.api_key.strip().lower() not in _PLACEHOLDER_KEYS)

    @property
    def live_mode_available(self) -> bool:
        return self.ai_configured and not self.force_demo_mode

    @property
    def default_mode(self) -> str:
        return "live" if self.live_mode_available else "demo"


def get_settings() -> Settings:
    """Read current settings from environment variables.

    Reading dynamically makes configuration predictable and easy to test.
    """
    api_key = os.getenv("NEBIUS_API_KEY", "").strip()
    base_url = os.getenv("NEBIUS_BASE_URL", DEFAULT_BASE_URL).strip().rstrip("/")
    model = os.getenv("NEBIUS_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    force_demo_mode = _parse_bool(os.getenv("PROJECTPROOF_DEMO_MODE"))

    raw_timeout = os.getenv("NEBIUS_TIMEOUT_SECONDS", str(DEFAULT_TIMEOUT_SECONDS)).strip()
    try:
        timeout_seconds = max(5.0, min(120.0, float(raw_timeout)))
    except ValueError:
        timeout_seconds = DEFAULT_TIMEOUT_SECONDS

    if not base_url:
        base_url = DEFAULT_BASE_URL

    return Settings(
        api_key=api_key,
        base_url=base_url,
        model=model,
        timeout_seconds=timeout_seconds,
        force_demo_mode=force_demo_mode,
    )

"""Application configuration loaded from environment variables and backend/.env.

Keeping config in one place makes it easy to switch between mock/demo mode and
live Gemini API calls without touching route handlers.
"""

from dataclasses import dataclass
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"
STATIONS_PATH = BASE_DIR / "stations.json"

# Check Google AI Studio for the latest Gemini Flash model name.
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"

# Load backend/.env if present; existing process env vars take precedence.
load_dotenv(ENV_PATH)


def _parse_bool(value: str) -> bool:
    """Interpret common truthy strings from environment variables."""
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_positive_int(value: str, default: int) -> int:
    """Safely parse a positive integer env var with a fallback default."""
    try:
        parsed = int(value.strip())
        return parsed if parsed > 0 else default
    except (ValueError, AttributeError):
        return default


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings for the backend."""

    gemini_api_key: str
    gemini_model: str
    mock_mode: bool
    max_upload_mb: int

    @property
    def max_upload_bytes(self) -> int:
        """Convert max upload size from megabytes to bytes."""
        return self.max_upload_mb * 1024 * 1024


def load_settings() -> Settings:
    """Read settings from environment, enabling mock mode if no API key is set."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "").strip() or DEFAULT_GEMINI_MODEL
    explicit_mock = _parse_bool(os.getenv("MOCK_MODE", ""))
    mock_mode = explicit_mock or (not api_key)
    max_upload_mb = _parse_positive_int(os.getenv("MAX_UPLOAD_MB", "8"), default=8)

    return Settings(
        gemini_api_key=api_key,
        gemini_model=model,
        mock_mode=mock_mode,
        max_upload_mb=max_upload_mb,
    )


settings = load_settings()

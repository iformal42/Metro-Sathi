"""Runtime settings, read once from environment variables.

Why a single settings object: every other module asks `get_settings()` instead
of reading os.environ directly, so there is exactly one place that decides
defaults (and tests can override env vars before the app starts).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

# backend/ folder (this file lives in backend/app/config.py).
BACKEND_DIR = Path(__file__).resolve().parent.parent
STATIONS_PATH = BACKEND_DIR / "stations.json"
STATIC_DIR = BACKEND_DIR / "static"

# Load backend/.env if present. Real environment variables win over the file,
# which is what you want on a server.
load_dotenv(BACKEND_DIR / ".env", override=False)

# Set GEMINI_MODEL to the latest Flash model available in AI Studio.
DEFAULT_MODEL = "gemini-2.5-flash"


def _env_bool(name: str, default: bool) -> bool:
    """Parse common truthy strings ("1", "true", "yes", "on")."""
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    """Immutable app settings. Build with `get_settings()`."""

    gemini_api_key: str
    gemini_model: str
    mock_mode: bool
    max_upload_mb: float
    gemini_timeout_s: float

    @property
    def max_upload_bytes(self) -> int:
        return int(self.max_upload_mb * 1024 * 1024)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Read settings from the environment (cached after the first call).

    MOCK_MODE is forced on when there is no API key, so the app always works
    out of the box for a demo, even before anyone has a Gemini key.
    """
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    return Settings(
        gemini_api_key=api_key,
        gemini_model=os.getenv("GEMINI_MODEL", "").strip() or DEFAULT_MODEL,
        mock_mode=_env_bool("MOCK_MODE", default=False) or not api_key,
        max_upload_mb=float(os.getenv("MAX_UPLOAD_MB", "8")),
        gemini_timeout_s=float(os.getenv("GEMINI_TIMEOUT_S", "30")),
    )

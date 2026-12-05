"""FastAPI entrypoint for Metro Saathi.

Loads stations.json once at startup, serves /api/health, /api/stations, and
/api/ask, and routes requests to mock mode or Gemini depending on config.
"""

from contextlib import asynccontextmanager
import json
import logging
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request

from app.config import STATIONS_PATH, settings
from app.gemini_client import ask_gemini
from app.mock import get_mock_response
from app.schemas import AskRequest, AskResponse, HealthResponse

logger = logging.getLogger("metro_saathi")


def load_stations(path: Path = STATIONS_PATH) -> dict:
    """Load station data once from disk, falling back safely before P3 adds it."""
    if not path.exists():
        logger.warning("stations.json not found at %s; using empty fallback until P3.", path)
        return {
            "_note": "stations.json not created yet (pending P3).",
            "city": "Pune",
            "lines": [],
            "interchanges": [],
        }

    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Load static station data once when the server boots."""
    application.state.stations = load_stations()
    yield


app = FastAPI(title="Metro Saathi API", lifespan=lifespan)


async def enforce_max_upload_size(request: Request) -> None:
    """Reject oversized requests with HTTP 413 before parsing large base64 strings."""
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > settings.max_upload_bytes:
                raise HTTPException(
                    status_code=413,
                    detail=f"Request exceeds {settings.max_upload_mb} MB limit.",
                )
        except ValueError:
            pass

    body = await request.body()
    if len(body) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Request exceeds {settings.max_upload_mb} MB limit.",
        )


def _has_any_input(payload: AskRequest) -> bool:
    """Verify the rider provided at least one of photo, audio, or non-empty text."""
    has_image = bool(payload.image_base64 and payload.image_base64.strip())
    has_audio = bool(payload.audio_base64 and payload.audio_base64.strip())
    has_text = bool(payload.text and payload.text.strip())
    return has_image or has_audio or has_text


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Report server readiness, whether mock mode is active, and configured model."""
    return HealthResponse(
        status="ok",
        mock_mode=settings.mock_mode,
        model=settings.gemini_model,
    )


@app.get("/api/stations")
def stations() -> dict:
    """Return the Pune Metro station dataset loaded at startup."""
    return app.state.stations


@app.post(
    "/api/ask",
    response_model=AskResponse,
    dependencies=[Depends(enforce_max_upload_size)],
)
async def ask(payload: AskRequest) -> AskResponse:
    """Answer a multimodal metro route question via mock data or Gemini."""
    if not _has_any_input(payload):
        raise HTTPException(
            status_code=400,
            detail="Please provide a photo, voice recording, or text question.",
        )

    if settings.mock_mode:
        return get_mock_response(payload, app.state.stations)

    return await ask_gemini(payload, app.state.stations)

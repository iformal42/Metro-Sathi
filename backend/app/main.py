"""FastAPI app: API routes + serving the built React app.

Request flow for POST /api/ask:
    validate body -> decode media -> (mock answer | Gemini answer) -> JSON
"""

from __future__ import annotations

import base64
import binascii
import json
import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import mock
from .config import STATIC_DIR, STATIONS_PATH, Settings, get_settings
from .errors import SaathiError
from .gemini_client import Media, ask_gemini
from .prompts import build_system_prompt, build_user_context
from .schemas import AskRequest, AskResponse, HealthResponse

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("metro_saathi")

# Formats Gemini accepts inline. We check early to give a clear error.
ALLOWED_IMAGE_MIMES = {"image/jpeg", "image/png", "image/webp", "image/heic", "image/heif"}
ALLOWED_AUDIO_MIMES = {
    "audio/webm", "audio/ogg", "audio/mp4", "audio/mpeg", "audio/mp3",
    "audio/wav", "audio/x-wav", "audio/aac", "audio/flac", "audio/aiff",
}


# ------------------------------------------------------------- startup -----

def load_stations() -> dict[str, Any]:
    """Read stations.json once. A broken file should stop the app at boot,
    not fail on the first rider's question."""
    with STATIONS_PATH.open(encoding="utf-8") as f:
        stations = json.load(f)
    mock.check_stations(stations)
    return stations


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load data and build the system prompt once, then keep them on app.state."""
    settings = get_settings()
    app.state.settings = settings
    app.state.stations = load_stations()
    app.state.system_prompt = build_system_prompt(app.state.stations)
    log.info("Metro Saathi ready (model=%s, mock_mode=%s)", settings.gemini_model, settings.mock_mode)
    yield


# Recent FastAPI versions ship built-in OpenTelemetry. It switches itself on
# when another package on the machine has set up OpenTelemetry, and then
# crashes every request if that package pinned an older opentelemetry-api.
# We don't use telemetry in this demo, so we turn it off explicitly.
_NO_TELEMETRY = {"tracing": False, "metrics": False, "logs": False}

app = FastAPI(
    title="Metro Saathi",
    version="1.0.0",
    lifespan=lifespan,
    telemetry=_NO_TELEMETRY,
)


@app.exception_handler(SaathiError)
async def saathi_error_handler(_: Request, exc: SaathiError) -> JSONResponse:
    """Every known failure becomes {"detail": "<friendly message>"}."""
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


# ------------------------------------------------------------- helpers -----

def _normalise_mime(mime: str | None, fallback: str) -> str:
    """'audio/webm;codecs=opus' -> 'audio/webm' (Gemini wants the bare type)."""
    return (mime or fallback).split(";")[0].strip().lower()


def _decode_media(
    data_b64: str | None, mime: str | None, fallback_mime: str,
    allowed: set[str], settings: Settings, what: str,
) -> Media | None:
    """Turn a base64 string into Media, enforcing type and size limits."""
    if not data_b64:
        return None
    clean_mime = _normalise_mime(mime, fallback_mime)
    if clean_mime not in allowed:
        raise SaathiError(f"Sorry, that {what} format ({clean_mime}) is not supported.", 415)
    # Accept data URLs too ("data:image/jpeg;base64,....").
    payload = data_b64.split(",", 1)[1] if data_b64.startswith("data:") else data_b64
    try:
        data = base64.b64decode(payload, validate=True)
    except (binascii.Error, ValueError):
        raise SaathiError(f"The {what} could not be read. Please try again.", 400)
    if len(data) > settings.max_upload_bytes:
        raise SaathiError(
            f"That {what} is too large (max {settings.max_upload_mb:g} MB).", 413
        )
    return Media(data=data, mime=clean_mime)


# -------------------------------------------------------------- routes -----

@app.get("/api/health", response_model=HealthResponse)
async def health(request: Request) -> HealthResponse:
    settings: Settings = request.app.state.settings
    return HealthResponse(mock_mode=settings.mock_mode, model=settings.gemini_model)


@app.get("/api/stations")
async def stations(request: Request) -> dict[str, Any]:
    """The raw station data; the UI uses it for line names and colours."""
    return request.app.state.stations


@app.post("/api/ask", response_model=AskResponse)
async def ask(body: AskRequest, request: Request) -> AskResponse:
    """Answer one rider question (photo and/or voice and/or text)."""
    if not body.has_input():
        raise SaathiError("Please ask a question by voice or text, or add a photo.", 400)

    settings: Settings = request.app.state.settings
    image = _decode_media(body.image_base64, body.image_mime, "image/jpeg",
                          ALLOWED_IMAGE_MIMES, settings, "photo")
    audio = _decode_media(body.audio_base64, body.audio_mime, "audio/webm",
                          ALLOWED_AUDIO_MIMES, settings, "recording")

    if settings.mock_mode:
        return mock.mock_answer(body)

    user_context = build_user_context(
        lang_hint=body.lang_hint, saved_places=body.saved_places, text=body.text,
        has_image=image is not None, has_audio=audio is not None,
    )
    answer = await ask_gemini(settings, request.app.state.system_prompt,
                              user_context, image=image, audio=audio)
    return AskResponse(**answer.model_dump(), mock=False)


@app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def api_not_found(path: str) -> JSONResponse:
    """Unknown /api URLs get a JSON 404 instead of the SPA's index.html."""
    return JSONResponse(status_code=404, content={"detail": f"Unknown API route: /api/{path}"})


# ---------------------------------------------------- frontend (SPA) -------
# Vite puts hashed JS/CSS in static/assets. Mount it only if the build exists,
# so the API still runs (and tests pass) before `npm run build`.

if (STATIC_DIR / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=STATIC_DIR / "assets"), name="assets")


@app.get("/{path:path}", include_in_schema=False)
async def spa(path: str):
    """Serve a real file if it exists (favicon etc.), otherwise index.html,
    so the single-page app handles every other URL itself."""
    candidate = (STATIC_DIR / path).resolve()
    if path and candidate.is_file() and STATIC_DIR.resolve() in candidate.parents:
        return FileResponse(candidate)
    index = STATIC_DIR / "index.html"
    if index.is_file():
        return FileResponse(index)
    return JSONResponse(
        status_code=503,
        content={"detail": "Frontend not built yet. Run `npm run build` in frontend/."},
    )

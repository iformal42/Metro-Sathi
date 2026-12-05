"""Gemini multimodal client — the only module in the app that talks to Gemini.

Handles base64/MIME decoding, single-turn multimodal request construction,
structured JSON parsing into AskAnswer, timeouts/retries, and friendly HTTP
error mapping.
"""

import asyncio
import base64
import binascii
import logging

from fastapi import HTTPException
from google import genai
from google.genai import errors, types
from pydantic import ValidationError

from app.config import settings
from app.prompts import build_system_prompt, build_user_context
from app.schemas import AskAnswer, AskRequest, AskResponse

logger = logging.getLogger("metro_saathi")

REQUEST_TIMEOUT_SECONDS = 30.0
MAX_ATTEMPTS = 2

SUPPORTED_IMAGE_MIMES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
    "image/heic",
    "image/heif",
}

SUPPORTED_AUDIO_MIMES = {
    "audio/webm",
    "audio/mp4",
    "audio/m4a",
    "audio/ogg",
    "audio/wav",
    "audio/mpeg",
    "audio/mp3",
    "audio/aac",
    "audio/flac",
}

_BLOCKED_FINISH_REASONS = {
    "SAFETY",
    "RECITATION",
    "BLOCKLIST",
    "PROHIBITED_CONTENT",
    "SPII",
    "IMAGE_SAFETY",
    "IMAGE_PROHIBITED_CONTENT",
    "MODEL_ARMOR",
}

_client: genai.Client | None = None


def _get_client() -> genai.Client:
    """Create the shared genai.Client lazily on first live request."""
    global _client
    if _client is None:
        if not settings.gemini_api_key:
            raise HTTPException(
                status_code=502,
                detail="API key problem: GEMINI_API_KEY is not configured.",
            )
        _client = genai.Client(
            api_key=settings.gemini_api_key,
            http_options=types.HttpOptions(timeout=int(REQUEST_TIMEOUT_SECONDS * 1000)),
        )
    return _client


def _normalize_mime(mime_type: str | None) -> str:
    """Strip parameters like ';codecs=opus' and lowercase the MIME type."""
    if not mime_type:
        return ""
    return mime_type.split(";", 1)[0].strip().lower()


def _decode_media(
    raw_value: str,
    explicit_mime: str | None,
    allowed_mimes: set[str],
    default_mime: str,
    kind_label: str,
) -> tuple[bytes, str]:
    """Decode plain base64 or a data: URL and validate its MIME type."""
    value = raw_value.strip()
    data_url_mime = ""
    b64_payload = value

    if value.startswith("data:"):
        if "," not in value:
            raise HTTPException(status_code=400, detail=f"Invalid {kind_label} data URL.")
        header, b64_payload = value.split(",", 1)
        data_url_mime = header[5:]  # strip "data:"

    mime = _normalize_mime(explicit_mime) or _normalize_mime(data_url_mime) or default_mime
    if mime == "image/jpg":
        mime = "image/jpeg"

    if mime not in allowed_mimes:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported {kind_label} format: {mime}.",
        )

    compact_b64 = "".join(b64_payload.split())
    try:
        decoded = base64.b64decode(compact_b64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(status_code=400, detail=f"Invalid {kind_label} base64 data.") from exc

    if not decoded:
        raise HTTPException(status_code=400, detail=f"Empty {kind_label} upload.")

    return decoded, mime


def _build_parts(request: AskRequest) -> list[types.Part]:
    """Assemble the single user turn containing optional photo, audio, and text context."""
    parts: list[types.Part] = []

    has_image = bool(request.image_base64 and request.image_base64.strip())
    has_audio = bool(request.audio_base64 and request.audio_base64.strip())

    if has_image:
        image_bytes, image_mime = _decode_media(
            request.image_base64,
            request.image_mime,
            SUPPORTED_IMAGE_MIMES,
            "image/jpeg",
            "image",
        )
        parts.append(types.Part.from_bytes(data=image_bytes, mime_type=image_mime))

    if has_audio:
        audio_bytes, audio_mime = _decode_media(
            request.audio_base64,
            request.audio_mime,
            SUPPORTED_AUDIO_MIMES,
            "audio/webm",
            "audio",
        )
        logger.info("Decoded audio upload: %d bytes (%s)", len(audio_bytes), audio_mime)
        parts.append(types.Part.from_bytes(data=audio_bytes, mime_type=audio_mime))

    user_context = build_user_context(
        lang_hint=request.lang_hint,
        saved_places=request.saved_places,
        text=request.text,
        has_image=has_image,
        has_audio=has_audio,
    )
    parts.append(types.Part.from_text(text=user_context))
    return parts


def _strip_code_fences(raw_text: str) -> str:
    """Remove markdown ```json fences if the model wrapped its JSON output."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned


def _check_blocked(response: types.GenerateContentResponse) -> None:
    """Raise 502 if Gemini blocked the prompt or candidate for safety/policy reasons."""
    prompt_feedback = getattr(response, "prompt_feedback", None)
    if prompt_feedback and getattr(prompt_feedback, "block_reason", None):
        raise HTTPException(
            status_code=502,
            detail="Gemini blocked this request. Please rephrase or try another photo.",
        )

    for candidate in getattr(response, "candidates", None) or []:
        reason = getattr(candidate, "finish_reason", None)
        reason_str = getattr(reason, "value", str(reason)) if reason is not None else ""
        if reason_str in _BLOCKED_FINISH_REASONS:
            raise HTTPException(
                status_code=502,
                detail="Gemini blocked this response. Please rephrase or try another photo.",
            )


def _parse_answer(response: types.GenerateContentResponse) -> AskAnswer:
    """Read response.parsed, falling back to JSON validation of response.text."""
    _check_blocked(response)

    if getattr(response, "parsed", None) is not None:
        try:
            return AskAnswer.model_validate(response.parsed)
        except ValidationError:
            pass

    raw_text = getattr(response, "text", None) or ""
    if raw_text.strip():
        try:
            return AskAnswer.model_validate_json(_strip_code_fences(raw_text))
        except ValidationError as exc:
            logger.warning("Gemini JSON did not match AskAnswer schema: %s", exc)

    raise HTTPException(
        status_code=502,
        detail="Gemini returned an unreadable response. Please try again.",
    )


def _map_api_error(exc: errors.APIError) -> HTTPException:
    """Translate Gemini APIError codes into friendly HTTP errors."""
    code = getattr(exc, "code", None) or 0
    details_text = f"{getattr(exc, 'status', '')} {getattr(exc, 'message', '')} {exc}".lower()

    if "api_key_invalid" in details_text or "api key" in details_text or code in (401, 403):
        return HTTPException(
            status_code=502,
            detail="API key problem: check GEMINI_API_KEY in backend/.env.",
        )
    if code == 429 or "resource_exhausted" in details_text or "quota" in details_text:
        return HTTPException(
            status_code=503,
            detail="Gemini quota reached. Please try again in a moment.",
        )
    if code in (408, 504) or "deadline_exceeded" in details_text:
        return HTTPException(
            status_code=504,
            detail="Gemini timed out. Please try again.",
        )
    if code == 400:
        return HTTPException(
            status_code=502,
            detail="Gemini rejected the request. Please check your photo or audio and try again.",
        )
    return HTTPException(
        status_code=502,
        detail="Gemini service error. Please try again.",
    )


def _is_transient_api_error(exc: errors.APIError) -> bool:
    """Retry only on 5xx server glitches or transient rate/timeout responses."""
    code = getattr(exc, "code", None) or 0
    return code >= 500 or code == 408


async def ask_gemini(request: AskRequest, stations: dict) -> AskResponse:
    """Send one multimodal request to Gemini and return a validated AskResponse."""
    client = _get_client()
    parts = _build_parts(request)
    config = types.GenerateContentConfig(
        system_instruction=build_system_prompt(stations),
        response_mime_type="application/json",
        response_schema=AskAnswer,
        temperature=0.2,
    )

    last_http_error: HTTPException | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = await asyncio.wait_for(
                client.aio.models.generate_content(
                    model=settings.gemini_model,
                    contents=parts,
                    config=config,
                ),
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
            answer = _parse_answer(response)
            return AskResponse(**answer.model_dump(), mock=False)
        except HTTPException:
            raise
        except (asyncio.TimeoutError, TimeoutError):
            last_http_error = HTTPException(
                status_code=504,
                detail="Gemini timed out. Please try again.",
            )
        except errors.APIError as exc:
            last_http_error = _map_api_error(exc)
            if not _is_transient_api_error(exc):
                raise last_http_error from exc
        except Exception as exc:
            logger.exception("Unexpected error talking to Gemini on attempt %d", attempt)
            last_http_error = HTTPException(
                status_code=502,
                detail="Could not reach Gemini right now. Please try again.",
            )

        if attempt < MAX_ATTEMPTS:
            logger.info("Retrying Gemini request (attempt %d of %d)...", attempt + 1, MAX_ATTEMPTS)
            await asyncio.sleep(0.5)

    assert last_http_error is not None
    raise last_http_error

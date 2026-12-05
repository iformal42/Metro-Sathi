"""The ONLY module that talks to Gemini.

Keeping all SDK calls here means:
  * the rest of the app never imports `google.genai`,
  * swapping models / SDK versions touches one file,
  * error handling (timeouts, quota, bad key) is consistent.

SDK: `google-genai` (import `from google import genai`).
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from functools import lru_cache

from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import ValidationError

from .config import Settings
from .errors import SaathiError
from .schemas import SaathiAnswer

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Media:
    """Raw bytes of a photo or voice clip plus its MIME type."""

    data: bytes
    mime: str


@lru_cache(maxsize=4)
def _client(api_key: str, timeout_s: float) -> genai.Client:
    """Create one client per key and reuse it (it keeps an HTTP connection pool)."""
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=int(timeout_s * 1000),  # the SDK expects milliseconds
            # One retry only: a rider is waiting, so fail fast and say so.
            retry_options=types.HttpRetryOptions(attempts=2),
        ),
    )


def _build_contents(user_context: str, image: Media | None, audio: Media | None) -> list:
    """Photo, audio and text go together in ONE user turn (multimodal)."""
    parts: list = []
    if image:
        parts.append(types.Part.from_bytes(data=image.data, mime_type=image.mime))
    if audio:
        parts.append(types.Part.from_bytes(data=audio.data, mime_type=audio.mime))
    parts.append(types.Part.from_text(text=user_context))
    return [types.Content(role="user", parts=parts)]


def _build_config(system_prompt: str) -> types.GenerateContentConfig:
    """Ask for JSON matching SaathiAnswer, so we never parse free text."""
    return types.GenerateContentConfig(
        system_instruction=system_prompt,
        response_mime_type="application/json",
        response_schema=SaathiAnswer,
        temperature=0.2,  # low: routes should be consistent, not creative
    )


def _friendly_api_error(err: genai_errors.APIError) -> SaathiError:
    """Map Gemini HTTP errors to messages a rider can understand."""
    code = getattr(err, "code", None) or 500
    # Gemini reports a bad key as HTTP 400 with reason API_KEY_INVALID,
    # so check for it before treating 400 as "bad photo/audio".
    key_problem = "API_KEY_INVALID" in str(err.details) or "API key" in (err.message or "")
    if code == 429:
        return SaathiError("Saathi is very busy right now. Please try again in a minute.", 503)
    if code in (401, 403) or key_problem:
        return SaathiError("Saathi is not set up correctly (API key problem).", 502)
    if code == 400:
        return SaathiError(
            "Saathi could not read that photo or recording. Please try again or type your question.",
            400,
        )
    return SaathiError("Saathi could not reach the AI service. Please try again.", 502)


def _parse_answer(response: types.GenerateContentResponse) -> SaathiAnswer:
    """Prefer the SDK's parsed object; fall back to validating the raw text."""
    if isinstance(response.parsed, SaathiAnswer):
        return response.parsed
    text = response.text or ""
    try:
        return SaathiAnswer.model_validate_json(text)
    except ValidationError as exc:
        log.warning("Gemini returned unexpected JSON: %s | %.300s", exc, text)
        raise SaathiError("Saathi got confused. Please ask again in a simpler way.", 502)


async def ask_gemini(
    settings: Settings,
    system_prompt: str,
    user_context: str,
    image: Media | None = None,
    audio: Media | None = None,
) -> SaathiAnswer:
    """Send one multimodal request and return a validated SaathiAnswer.

    Raises SaathiError with a friendly message on any failure.
    """
    client = _client(settings.gemini_api_key, settings.gemini_timeout_s)
    try:
        # wait_for is a hard stop in case the transport ignores its timeout.
        response = await asyncio.wait_for(
            client.aio.models.generate_content(
                model=settings.gemini_model,
                contents=_build_contents(user_context, image, audio),
                config=_build_config(system_prompt),
            ),
            timeout=settings.gemini_timeout_s + 5,
        )
    except asyncio.TimeoutError:
        raise SaathiError("Saathi took too long to answer. Please try again.", 504)
    except genai_errors.APIError as exc:
        log.warning("Gemini API error: %s", exc)
        raise _friendly_api_error(exc) from exc
    except Exception as exc:  # network errors, DNS, proxy, etc.
        log.exception("Unexpected error calling Gemini")
        raise SaathiError("Saathi could not reach the AI service. Please try again.", 502) from exc
    return _parse_answer(response)

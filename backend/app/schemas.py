"""Pydantic models: the API contract between frontend, backend and Gemini.

There are two response models on purpose:
  * `SaathiAnswer`  - exactly what we ask Gemini to return (used as
                      `response_schema`, so Gemini is forced into this shape).
  * `AskResponse`   - what the API returns to the browser: SaathiAnswer plus
                      fields only the server knows (`mock`).
Keeping them separate means Gemini never has to "guess" server-side fields.
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

Language = Literal["mr", "hi", "en"]
LangHint = Literal["auto", "mr", "hi", "en"]
LineId = Literal["purple", "aqua", "pink"]
StepKind = Literal["metro", "interchange", "walk", "auto", "bus", "info"]
Confidence = Literal["high", "medium", "low"]


# ---------------------------------------------------------------- request ---

class SavedPlace(BaseModel):
    """A place the rider saved on their phone, e.g. Home -> "Kothrud"."""

    label: str = Field(..., min_length=1, max_length=40)
    place: str = Field(..., min_length=1, max_length=200)


class AskRequest(BaseModel):
    """Body of POST /api/ask. Media arrives as base64 strings (simple JSON,
    no multipart), which is fine for a compressed photo + a short voice clip."""

    image_base64: Optional[str] = None
    image_mime: Optional[str] = None
    audio_base64: Optional[str] = None
    audio_mime: Optional[str] = None
    text: Optional[str] = Field(default=None, max_length=1000)
    lang_hint: LangHint = "auto"
    saved_places: list[SavedPlace] = Field(default_factory=list, max_length=10)

    def has_input(self) -> bool:
        """True if the rider gave us at least something to work with."""
        return any(
            (value or "").strip()
            for value in (self.image_base64, self.audio_base64, self.text)
        )


# --------------------------------------------------------------- response ---

class Step(BaseModel):
    """One line of the route card, e.g. "Take Aqua Line towards Ramwadi"."""

    kind: StepKind
    text: str
    # Only set for metro / interchange steps; drives the coloured line badge.
    line_id: Optional[LineId] = None


class SaathiAnswer(BaseModel):
    """The structured answer Gemini must produce (also the mock's shape)."""

    language: Language
    heard: str
    summary: str
    steps: list[Step]
    confidence: Confidence
    follow_up_question: Optional[str] = None
    speak_text: str


class AskResponse(SaathiAnswer):
    """Body returned by POST /api/ask."""

    mock: bool = False


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    mock_mode: bool
    model: str

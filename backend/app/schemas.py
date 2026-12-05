"""Pydantic schemas defining the Metro Saathi HTTP API contract.

These models lock down the JSON shapes shared between the frontend, mock mode,
and Gemini structured output so every layer speaks the same contract.
"""

from typing import Literal, Optional
from pydantic import BaseModel, Field

LanguageHint = Literal["auto", "mr", "hi", "en"]
LanguageCode = Literal["mr", "hi", "en"]
StepKind = Literal["metro", "interchange", "walk", "auto", "bus", "info"]
ConfidenceLevel = Literal["high", "medium", "low"]
LineId = Literal["purple", "aqua", "pink"]


class SavedPlace(BaseModel):
    """A rider-saved shortcut such as Home or Office."""

    label: str
    place: str


class AskRequest(BaseModel):
    """Multimodal request payload accepted by POST /api/ask."""

    image_base64: Optional[str] = None
    image_mime: Optional[str] = None
    audio_base64: Optional[str] = None
    audio_mime: Optional[str] = None
    text: Optional[str] = None
    lang_hint: LanguageHint = "auto"
    saved_places: list[SavedPlace] = Field(default_factory=list)


class RouteStep(BaseModel):
    """One clear, actionable step in the rider's journey."""

    kind: StepKind
    text: str
    line_id: Optional[LineId] = None


class AskAnswer(BaseModel):
    """Structured answer returned by Gemini (before adding the server mock flag)."""

    language: LanguageCode
    heard: str
    summary: str
    steps: list[RouteStep]
    confidence: ConfidenceLevel
    follow_up_question: Optional[str] = None
    speak_text: str


class AskResponse(AskAnswer):
    """Full API response returned by POST /api/ask."""

    mock: bool


class HealthResponse(BaseModel):
    """Response shape for GET /api/health."""

    status: str
    mock_mode: bool
    model: str

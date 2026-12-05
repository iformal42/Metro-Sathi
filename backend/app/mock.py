"""Canned answers for MOCK_MODE (no Gemini key, offline demos, tests).

The answers are hand-written but use REAL station names: `_check_stations`
runs at startup and fails loudly if a name here is missing from
stations.json, so the mock can never drift from the data.
"""

from __future__ import annotations

import re
from typing import Any

from .schemas import AskRequest, AskResponse, Language, Step

# --- Station names used below (must exist in stations.json) ---------------
MOCK_STATIONS = [
    "Pune Railway Station", "Civil Court", "Infosys Phase 2", "Megapolis Circle",
    "Swargate", "PCMC", "Ramwadi", "Vanaz", "Kalyani Nagar",
]

# English: Pune Railway Station -> Hinjewadi (Infosys Phase 2), via Civil Court.
_EN = dict(
    language="en",
    heard="How do I go from Pune Railway Station to Infosys Phase 2 in Hinjewadi?",
    summary="Take the Aqua Line to Civil Court, then the Pink Line to Infosys Phase 2.",
    steps=[
        Step(kind="metro", line_id="aqua",
             text="At Pune Railway Station, take the Aqua Line towards Vanaz."),
        Step(kind="metro", line_id="aqua", text="Get off at Civil Court (2 stops)."),
        Step(kind="interchange", line_id="pink",
             text="Change to the Pink Line at Civil Court. Follow the pink signs."),
        Step(kind="metro", line_id="pink",
             text="Take the Pink Line towards Megapolis Circle."),
        Step(kind="metro", line_id="pink", text="Get off at Infosys Phase 2 (18 stops)."),
        Step(kind="walk", text="Approx. 5 min walk to the Infosys gate."),
    ],
    confidence="high",
    follow_up_question=None,
    speak_text=("Take the Aqua Line towards Vanaz to Civil Court. Change to the Pink Line "
                "towards Megapolis Circle and get off at Infosys Phase 2."),
)

# Marathi: Swargate -> Pune Railway Station, via Civil Court.
_MR = dict(
    language="mr",
    heard="स्वारगेटहून पुणे रेल्वे स्टेशनला कसं जायचं?",
    summary="स्वारगेटहून पर्पल लाईनने सिव्हिल कोर्टला जा, तिथून ॲक्वा लाईनने पुणे रेल्वे स्टेशन.",
    steps=[
        Step(kind="metro", line_id="purple",
             text="Swargate (स्वारगेट) ला पर्पल लाईन, PCMC दिशेची गाडी पकडा."),
        Step(kind="metro", line_id="purple", text="Civil Court (सिव्हिल कोर्ट) ला उतरा (3 स्टेशन)."),
        Step(kind="interchange", line_id="aqua",
             text="सिव्हिल कोर्टला ॲक्वा लाईनसाठी फलाट बदला."),
        Step(kind="metro", line_id="aqua",
             text="Ramwadi (रामवाडी) दिशेची गाडी पकडा."),
        Step(kind="metro", line_id="aqua",
             text="Pune Railway Station ला उतरा (2 स्टेशन)."),
    ],
    confidence="high",
    follow_up_question=None,
    speak_text=("स्वारगेटहून पीसीएमसी दिशेची पर्पल लाईन पकडा. सिव्हिल कोर्टला उतरून "
                "रामवाडी दिशेची ॲक्वा लाईन पकडा. पुणे रेल्वे स्टेशनला उतरा."),
)

# Hindi: Vanaz -> Kalyani Nagar, single line + approximate last mile.
_HI = dict(
    language="hi",
    heard="वनाज़ से कल्याणी नगर कैसे जाऊँ?",
    summary="वनाज़ से एक्वा लाइन सीधे कल्याणी नगर जाती है, लाइन बदलने की ज़रूरत नहीं।",
    steps=[
        Step(kind="metro", line_id="aqua",
             text="Vanaz (वनाज़) से एक्वा लाइन, Ramwadi की तरफ़ वाली ट्रेन लें।"),
        Step(kind="metro", line_id="aqua",
             text="Kalyani Nagar (कल्याणी नगर) पर उतरें (14 स्टेशन)।"),
        Step(kind="auto", text="आगे जाना हो तो ऑटो लें (अनुमानित 5–10 मिनट)।"),
    ],
    confidence="medium",
    follow_up_question="कल्याणी नगर में आपको ठीक कहाँ जाना है?",
    speak_text=("वनाज़ से रामवाडी की तरफ़ वाली एक्वा लाइन लें और कल्याणी नगर पर उतरें। "
                "लाइन बदलने की ज़रूरत नहीं है।"),
)

_ANSWERS: dict[str, dict[str, Any]] = {"en": _EN, "mr": _MR, "hi": _HI}

# A few very common words that tell Marathi and Hindi apart. Crude, but
# good enough to pick a demo answer; the real app lets Gemini decide.
_MARATHI_HINTS = ("आहे", "मला", "कसं", "कसे", "जायचं", "जायचे", "कुठे", "हून", "ला ")
_HINDI_HINTS = ("है", "मुझे", "कैसे", "जाना", "जाऊँ", "कहाँ", "से ")
_DEVANAGARI = re.compile(r"[ऀ-ॿ]")


def check_stations(stations: dict[str, Any]) -> None:
    """Fail fast at startup if a mock station name is not in stations.json."""
    known = {name for line in stations["lines"] for name in line["stations"]}
    missing = [name for name in MOCK_STATIONS if name not in known]
    if missing:
        raise RuntimeError(f"mock.py uses unknown stations: {missing}")


def detect_language(text: str | None) -> Language:
    """Guess mr / hi / en from typed text (demo-grade heuristic)."""
    if not text or not _DEVANAGARI.search(text):
        return "en"
    marathi = sum(hint in text for hint in _MARATHI_HINTS)
    hindi = sum(hint in text for hint in _HINDI_HINTS)
    return "mr" if marathi >= hindi else "hi"


def mock_answer(request: AskRequest) -> AskResponse:
    """Pick a canned answer by language hint, else by the typed text."""
    language = request.lang_hint if request.lang_hint != "auto" else detect_language(request.text)
    answer = dict(_ANSWERS[language])
    if request.text and request.text.strip():
        # Echo what was typed, so the demo feels responsive.
        answer["heard"] = request.text.strip()
    return AskResponse(**answer, mock=True)

"""Canned multilingual responses for offline/demo mode without a Gemini key.

Mock mode keeps the team unblocked on patchy train Wi-Fi and lets the frontend
and API contract be verified end-to-end before P4 wires up live Gemini calls.
"""

from app.schemas import AskRequest, AskResponse, LanguageCode, RouteStep

# Common Devanagari markers to tell Marathi apart from Hindi when lang_hint="auto".
_MARATHI_CHARS = set("ळॲऑ")
_MARATHI_WORDS = ("आहे", "कसे", "जावे", "मला", "पासून", "पर्यंत", "कुठे", "माझ्या", "स्टेशन")
_HINDI_WORDS = ("है", "कैसे", "जाना", "मुझे", "कहाँ", "से", "तक", "मेरा", "स्टेशन")


def _has_devanagari(text: str) -> bool:
    """Return True if text contains any Devanagari Unicode character."""
    for ch in text:
        if "\u0900" <= ch <= "\u097f":
            return True
    return False


def detect_language(lang_hint: str, text: str | None) -> LanguageCode:
    """Choose 'mr', 'hi', or 'en' from an explicit hint or the input script."""
    if lang_hint in ("mr", "hi", "en"):
        return lang_hint

    sample = (text or "").strip()
    if not sample or not _has_devanagari(sample):
        return "en"

    if any(ch in _MARATHI_CHARS for ch in sample) or any(word in sample for word in _MARATHI_WORDS):
        return "mr"

    if any(word in sample for word in _HINDI_WORDS):
        return "hi"

    # Default Devanagari queries on Pune Metro to Marathi when ambiguous.
    return "mr"


def _pick_station_names(stations: dict) -> dict[str, str]:
    """Read real station names from stations.json when available, with safe fallbacks."""
    defaults = {
        "aqua_start": "Vanaz",
        "aqua_end": "Ramwadi",
        "interchange": "District Court",
        "purple_station": "Shivajinagar",
        "purple_end": "Swargate",
    }

    lines = stations.get("lines") or []
    line_map = {line.get("id"): line for line in lines if isinstance(line, dict)}

    aqua_stations = (line_map.get("aqua") or {}).get("stations") or []
    purple_stations = (line_map.get("purple") or {}).get("stations") or []
    interchanges = stations.get("interchanges") or []

    if aqua_stations:
        defaults["aqua_start"] = aqua_stations[0]
        defaults["aqua_end"] = aqua_stations[-1]
    if purple_stations:
        defaults["purple_end"] = purple_stations[-1]
        if len(purple_stations) > 1:
            defaults["purple_station"] = purple_stations[1]
    if interchanges and isinstance(interchanges[0], dict) and interchanges[0].get("station"):
        defaults["interchange"] = interchanges[0]["station"]

    return defaults


def get_mock_response(request: AskRequest, stations: dict) -> AskResponse:
    """Return a realistic canned route response in Marathi, Hindi, or English."""
    lang = detect_language(request.lang_hint, request.text)
    names = _pick_station_names(stations)
    user_text = (request.text or "").strip()

    if lang == "mr":
        heard = user_text or "मला शिवाजीनगरला जायचे आहे."
        return AskResponse(
            language="mr",
            heard=heard,
            summary=(
                f"{names['aqua_start']} वरून अ‍ॅक्वा लाईनने {names['interchange']} पर्यंत जा "
                f"आणि तिथे पर्पल लाईन बदलून {names['purple_station']} ला उतरा."
            ),
            steps=[
                RouteStep(
                    kind="metro",
                    line_id="aqua",
                    text=f"{names['aqua_start']} येथून {names['aqua_end']} दिशेने अ‍ॅक्वा लाईन पकडा.",
                ),
                RouteStep(
                    kind="interchange",
                    line_id="purple",
                    text=f"{names['interchange']} येथे पर्पल लाईनवर बदला.",
                ),
                RouteStep(
                    kind="metro",
                    line_id="purple",
                    text=f"{names['purple_station']} स्टेशनवर उतरा.",
                ),
                RouteStep(
                    kind="auto",
                    text="पुढील प्रवासासाठी स्टेशनबाहेरून रिक्षा घ्या (अंदाजे १० मिनिटे).",
                ),
            ],
            confidence="medium",
            follow_up_question="तुम्ही सध्या कोणत्या स्टेशनवरून प्रवास सुरू करत आहात?",
            speak_text=(
                f"{names['aqua_start']} वरून अ‍ॅक्वा लाईन पकडा. {names['interchange']} येथे "
                f"पर्पल लाईन बदला आणि {names['purple_station']} ला उतरा."
            ),
            mock=True,
        )

    if lang == "hi":
        heard = user_text or "मुझे शिवाजीनगर कैसे जाना है?"
        return AskResponse(
            language="hi",
            heard=heard,
            summary=(
                f"{names['aqua_start']} से एक्वा लाइन लेकर {names['interchange']} जाएं, "
                f"फिर पर्पल लाइन बदलकर {names['purple_station']} उतरें।"
            ),
            steps=[
                RouteStep(
                    kind="metro",
                    line_id="aqua",
                    text=f"{names['aqua_start']} से {names['aqua_end']} की ओर एक्वा लाइन लें।",
                ),
                RouteStep(
                    kind="interchange",
                    line_id="purple",
                    text=f"{names['interchange']} पर पर्पल लाइन में बदलें।",
                ),
                RouteStep(
                    kind="metro",
                    line_id="purple",
                    text=f"{names['purple_station']} स्टेशन पर उतरें।",
                ),
                RouteStep(
                    kind="auto",
                    text="आगे जाने के लिए स्टेशन के बाहर से ऑटो लें (लगभग 10 मिनट)।",
                ),
            ],
            confidence="medium",
            follow_up_question="आप अभी किस मेट्रो स्टेशन से सफर शुरू कर रहे हैं?",
            speak_text=(
                f"{names['aqua_start']} से एक्वा लाइन लें। {names['interchange']} पर "
                f"पर्पल लाइन बदलें और {names['purple_station']} स्टेशन पर उतरें।"
            ),
            mock=True,
        )

    heard = user_text or "How do I go to Baner?"
    return AskResponse(
        language="en",
        heard=heard,
        summary=(
            f"Demo route: take the Aqua Line towards {names['aqua_end']}, change at "
            f"{names['interchange']} for {names['purple_station']}, then take an auto."
        ),
        steps=[
            RouteStep(
                kind="metro",
                line_id="aqua",
                text=f"Board the Aqua Line from {names['aqua_start']} towards {names['aqua_end']}.",
            ),
            RouteStep(
                kind="interchange",
                line_id="purple",
                text=f"Change to the Purple Line at {names['interchange']}.",
            ),
            RouteStep(
                kind="metro",
                line_id="purple",
                text=f"Get off at {names['purple_station']} station.",
            ),
            RouteStep(
                kind="auto",
                text="Take an auto outside the station to your destination (approx. 15 min).",
            ),
        ],
        confidence="medium",
        follow_up_question="Which station are you starting from right now?",
        speak_text=(
            f"Take the Aqua Line towards {names['aqua_end']}, change to the Purple Line "
            f"at {names['interchange']}, get off at {names['purple_station']}, and take an auto."
        ),
        mock=True,
    )

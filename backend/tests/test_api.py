"""API tests. They always run in MOCK_MODE, so no Gemini key or network is needed."""

import os

# Must be set before the app (and its settings) are imported.
os.environ["MOCK_MODE"] = "true"
os.environ.pop("GEMINI_API_KEY", None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    # The `with` block runs the lifespan (loads stations.json).
    with TestClient(app) as c:
        yield c


def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["mock_mode"] is True
    assert body["model"]


def test_stations(client):
    res = client.get("/api/stations")
    assert res.status_code == 200
    line_ids = {line["id"] for line in res.json()["lines"]}
    assert line_ids == {"purple", "aqua", "pink"}


def test_ask_with_text(client):
    res = client.post("/api/ask", json={"text": "How do I reach Hinjewadi?", "lang_hint": "auto"})
    assert res.status_code == 200
    body = res.json()
    assert body["mock"] is True
    assert body["language"] == "en"
    assert body["heard"] == "How do I reach Hinjewadi?"
    assert body["steps"] and all(step["text"] for step in body["steps"])
    assert body["confidence"] in {"high", "medium", "low"}
    assert body["speak_text"]


@pytest.mark.parametrize(
    "text, expected",
    [("स्वारगेटहून स्टेशनला कसं जायचं?", "mr"), ("मुझे कल्याणी नगर कैसे जाना है?", "hi")],
)
def test_ask_detects_language(client, text, expected):
    res = client.post("/api/ask", json={"text": text})
    assert res.status_code == 200
    assert res.json()["language"] == expected


def test_ask_with_empty_body_returns_400(client):
    res = client.post("/api/ask", json={})
    assert res.status_code == 400
    assert "detail" in res.json()


def test_ask_rejects_bad_base64(client):
    res = client.post("/api/ask", json={"image_base64": "not base64!!", "image_mime": "image/jpeg"})
    assert res.status_code == 400


def test_unknown_api_route_is_json_404(client):
    res = client.get("/api/nope")
    assert res.status_code == 404

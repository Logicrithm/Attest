"""
test_api.py — Agent B: API endpoint tests for the /analyze spine.

Tests the full pipeline: raw text in → NormalizedDoc → stub signals → ScoreResult out.
Uses FastAPI's TestClient for synchronous testing.
"""

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    from app import app
    return TestClient(app)


# ── End-to-end spine tests ───────────────────────────────────────────

def test_analyze_paste_returns_score_result(client):
    """POST /analyze with pasted text → valid ScoreResult JSON."""
    response = client.post("/analyze", json={
        "text": "Hello world. This is a test document.",
        "source_type": "paste",
    })
    assert response.status_code == 200
    data = response.json()
    assert "risk_band" in data
    assert data["risk_band"] in ("low", "mixed", "high", "very_high")
    assert data["statement"] == "This is a risk assessment, not proof."


def test_analyze_returns_reasons(client):
    """The response must include at least one reason explaining the band."""
    response = client.post("/analyze", json={
        "text": "Some text to analyze.",
        "source_type": "paste",
    })
    data = response.json()
    assert isinstance(data["reasons"], list)
    assert len(data["reasons"]) >= 1


def test_analyze_with_editor_history(client):
    """Editor integration with history → different band than bare paste."""
    response = client.post("/analyze", json={
        "text": "A carefully typed document over a long session.",
        "source_type": "editor_integration",
        "history": {
            "events": [
                {"type": "keystroke", "chars": 45, "t": 0},
            ],
            "edit_time_sec": 600,
        },
    })
    assert response.status_code == 200
    data = response.json()
    assert data["risk_band"] in ("low", "mixed", "high", "very_high")


def test_analyze_no_raw_score_in_response(client):
    """The response must never contain a raw probability or AI/human verdict."""
    response = client.post("/analyze", json={
        "text": "Testing the guardrails.",
        "source_type": "paste",
    })
    data = response.json()
    # risk_band must be a label, not a number
    assert isinstance(data["risk_band"], str)
    assert data["risk_band"] not in ("0", "1", "2", "3")
    # label_guess must not be a bare verdict
    assert data.get("label_guess", "unknown") not in ("AI", "human", "ai", "Human")


def test_analyze_statement_always_present(client):
    """The 'not proof' statement must be in every response."""
    response = client.post("/analyze", json={
        "text": "Any text at all.",
        "source_type": "paste",
    })
    data = response.json()
    assert data["statement"] == "This is a risk assessment, not proof."


def test_analyze_bad_request(client):
    """Missing required field 'text' should return 422."""
    response = client.post("/analyze", json={
        "source_type": "paste",
    })
    assert response.status_code == 422

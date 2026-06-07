"""
test_integration.py — End-to-end integration tests.

Tests the full pipeline with REAL signal agents (no stubs):
  raw text → Ingest → Statistical + ProcessEvidence + Provenance → Scorer → ScoreResult

Standing rule: "Does a test exist for the most sympathetic user?"
"""

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    from app import app
    return TestClient(app)


# ── The sympathetic user: a human paste ──────────────────────────────

def test_human_paste_is_not_punished(client):
    """
    THE most sympathetic user: a student pastes their own hand-written essay.
    No history, no watermark. The system must NOT return 'high' or 'very_high'.

    Manager decision: no-history → MIXED (uncertain, not suspicious).
    Without provenance, LOW is floored at MIXED.
    """
    response = client.post("/analyze", json={
        "text": (
            "When I was twelve, my grandmother taught me how to bake bread. "
            "The flour dusted her apron like snow, and the kitchen smelled of "
            "yeast and warmth. I remember kneading the dough until my arms ached. "
            "Those Sunday mornings shaped who I am — patient, deliberate, "
            "a little stubborn."
        ),
        "source_type": "paste",
    })
    assert response.status_code == 200
    data = response.json()
    assert data["risk_band"] in ("low", "mixed"), (
        f"A human paste should not be flagged as {data['risk_band']}"
    )
    assert data["statement"] == "This is a risk assessment, not proof."


# ── Editor integration with genuine typing ───────────────────────────

def test_genuine_editor_session(client):
    """
    A document typed over 10 minutes with a small URL paste.
    Should be LOW or MIXED — never HIGH.
    """
    response = client.post("/analyze", json={
        "text": (
            "This document explores the relationship between education "
            "and social mobility in developing nations. According to a "
            "study by the World Bank (https://worldbank.org/education), "
            "investment in primary education yields the highest returns. "
            "My research extends this finding by examining rural schools."
        ),
        "source_type": "editor_integration",
        "history": {
            "events": [
                {"type": "keystroke", "chars": 280, "t": 0},
                {"type": "paste", "chars": 40, "t": 300},
                {"type": "keystroke", "chars": 100, "t": 310},
            ],
            "edit_time_sec": 600,
        },
    })
    assert response.status_code == 200
    data = response.json()
    assert data["risk_band"] in ("low", "mixed")


# ── Heavily pasted document ──────────────────────────────────────────

def test_heavily_pasted_document(client):
    """
    A document where most content was pasted in one go.
    Should be flagged as HIGH.
    """
    pasted_text = "AI generated content " * 100  # 2100 chars
    response = client.post("/analyze", json={
        "text": pasted_text,
        "source_type": "editor_integration",
        "history": {
            "events": [
                {"type": "keystroke", "chars": 10, "t": 0},
                {"type": "paste", "chars": 2090, "t": 5},
            ],
            "edit_time_sec": 10,
        },
    })
    assert response.status_code == 200
    data = response.json()
    assert data["risk_band"] == "high"


# ── Guardrails hold end-to-end ───────────────────────────────────────

def test_no_very_high_without_watermark(client):
    """No document without a watermark should ever reach very_high."""
    response = client.post("/analyze", json={
        "text": "Suspicious looking text " * 50,
        "source_type": "paste",
    })
    data = response.json()
    assert data["risk_band"] != "very_high"


def test_statement_present_end_to_end(client):
    """The 'not proof' statement is present in every real response."""
    response = client.post("/analyze", json={
        "text": "Any document at all.",
        "source_type": "paste",
    })
    data = response.json()
    assert data["statement"] == "This is a risk assessment, not proof."


def test_response_shape(client):
    """Full response contains all ScoreResult fields."""
    response = client.post("/analyze", json={
        "text": "Checking the output shape.",
        "source_type": "paste",
    })
    data = response.json()
    assert "risk_band" in data
    assert "confidence" in data
    assert "reasons" in data
    assert "label_guess" in data
    assert "statement" in data
    assert isinstance(data["reasons"], list)
    assert len(data["reasons"]) >= 1
    assert 0.0 <= data["confidence"] <= 1.0


def test_label_guess_is_hedged(client):
    """label_guess must use hedged language, not bare AI/human verdicts."""
    response = client.post("/analyze", json={
        "text": "Test the label.",
        "source_type": "paste",
    })
    data = response.json()
    assert data["label_guess"] not in ("AI", "human", "ai", "Human", "unknown")

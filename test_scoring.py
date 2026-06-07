"""
test_scoring.py — Agent B tests (CORRECTED, manager-reviewed).

Includes the cases the old version missed:
  - test_no_history_is_not_high: the false-positive fix
  - test_no_history_cannot_be_cleared_to_low: the symmetric floor
  - test_single_large_paste_flagged: the large-paste-block catch

Standing rule: when an agent hands you judgment code, the question
isn't "do the tests pass" — it's "does a test exist for the most
sympathetic user."
"""

import pytest
from contracts import ProvenanceSignal, ProcessEvidence, StatisticalSignal
from scoring import Score

S = Score()


# ── Provenance dominates ─────────────────────────────────────────────

def test_watermark_dominates():
    """AI watermark → VERY_HIGH, regardless of all other signals."""
    r = S.score(ProvenanceSignal(True, "ai_watermark"),
                ProcessEvidence(has_history=True, paste_ratio=0.0),
                StatisticalSignal(doc_score=0.0))
    assert r.risk_band == "very_high"


def test_human_credential_clears():
    """Human credential → LOW, even with a high soft score."""
    r = S.score(ProvenanceSignal(True, "human_credential"),
                ProcessEvidence(has_history=False),
                StatisticalSignal(doc_score=0.99))
    assert r.risk_band == "low"


# ── Process evidence + statistical interaction ───────────────────────

def test_genuine_history_overrides_high_soft_signal():
    """Genuine history + HIGH stat must NOT reach very_high (one-step nudge only)."""
    r = S.score(ProvenanceSignal(False),
                ProcessEvidence(has_history=True, paste_ratio=0.1,
                                total_edit_time_sec=40, largest_paste_chars=200,
                                doc_length_chars=4000),
                StatisticalSignal(doc_score=0.9))
    assert r.risk_band in ("low", "mixed")


# ── THE FIX: false-positive guardrails the old version missed ────────

def test_no_history_is_not_high():
    """A plain human paste with a neutral detector must NOT be HIGH.
    Unverifiable = uncertain, not suspicious."""
    r = S.score(ProvenanceSignal(False),
                ProcessEvidence(has_history=False, doc_length_chars=4000),
                StatisticalSignal(doc_score=0.5))
    assert r.risk_band == "mixed"


def test_no_history_cannot_be_cleared_to_low():
    """Soft signal alone must not clear an unverifiable document.
    LOW requires real positive evidence."""
    r = S.score(ProvenanceSignal(False),
                ProcessEvidence(has_history=False),
                StatisticalSignal(doc_score=0.1))
    assert r.risk_band == "mixed"  # floored at MIXED, not LOW


# ── Caps ─────────────────────────────────────────────────────────────

def test_soft_signal_cannot_reach_very_high():
    """No provenance → capped at HIGH no matter how high the soft score."""
    r = S.score(ProvenanceSignal(False),
                ProcessEvidence(has_history=True, paste_ratio=0.9,
                                doc_length_chars=4000, largest_paste_chars=100),
                StatisticalSignal(doc_score=0.99))
    assert r.risk_band == "high"


# ── Large-paste-block detection ──────────────────────────────────────

def test_single_large_paste_flagged():
    """Low overall paste ratio but one huge pasted block → HIGH."""
    r = S.score(ProvenanceSignal(False),
                ProcessEvidence(has_history=True, paste_ratio=0.2,
                                total_edit_time_sec=40,
                                largest_paste_chars=3000, doc_length_chars=4000),
                StatisticalSignal(doc_score=0.5))
    assert r.risk_band == "high"


# ── Output shape & guardrails ────────────────────────────────────────

def test_no_raw_score_in_output():
    """No raw probability or percentage should leak into reasons or labels."""
    r = S.score(ProvenanceSignal(False), ProcessEvidence(),
                StatisticalSignal(doc_score=0.88))
    blob = " ".join(r.reasons + [r.risk_band, r.label_guess]).lower()
    assert "0.88" not in blob and "%" not in blob
    assert r.risk_band in ("low", "mixed", "high", "very_high")


def test_statement_always_present():
    """The 'not proof' statement must be in every response."""
    r = S.score(ProvenanceSignal(False), ProcessEvidence(), StatisticalSignal())
    assert r.statement == "This is a risk assessment, not proof."


# ── Nudge reason truthfulness ────────────────────────────────────────

def test_cancelled_nudge_says_floored():
    """When nudge-down is cancelled by the MIXED floor, reason must say
    'floored at mixed', NOT 'nudged down one step'."""
    r = S.score(ProvenanceSignal(False),
                ProcessEvidence(has_history=False),
                StatisticalSignal(doc_score=0.1))
    reasons_blob = " ".join(r.reasons).lower()
    assert "nudged down" not in reasons_blob, "Claimed a nudge that didn't happen"
    assert "floored" in reasons_blob or "can't be cleared" in reasons_blob


def test_successful_nudge_shows_reason():
    """When a nudge actually moves the band, the reason must say so."""
    # Genuine history (base=LOW, low_allowed=True) + high stat → nudge up to MIXED
    r = S.score(ProvenanceSignal(False),
                ProcessEvidence(has_history=True, paste_ratio=0.1,
                                total_edit_time_sec=40, largest_paste_chars=100,
                                doc_length_chars=4000),
                StatisticalSignal(doc_score=0.9))
    reasons_blob = " ".join(r.reasons).lower()
    assert "nudged up" in reasons_blob

def test_short_realistic_edit_time():
    """A realistic short edit time (~40s) for a short paragraph must yield LOW."""
    r = S.score(ProvenanceSignal(False),
                ProcessEvidence(has_history=True, paste_ratio=0.0,
                                total_edit_time_sec=40, largest_paste_chars=0,
                                doc_length_chars=150),
                StatisticalSignal(doc_score=0.1))
    assert r.risk_band == "low"

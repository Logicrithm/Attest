"""
test_process_evidence.py — Tests for the Process-Evidence Engine (Agent D).

Covers:
  - Spec-mandated tests (paste has no history, typed history detected)
  - Sympathetic user: a human who pastes a short citation/URL into an
    otherwise fully-typed document should NOT have an inflated paste_ratio.
  - Edge cases: empty events list, keystroke-only history, doc_length_chars=0.
"""

import pytest
from contracts import NormalizedDoc, ProcessEvidence
from process_evidence import ProcessEvidenceEngine


# ── Spec-mandated tests ──────────────────────────────────────────────

def test_paste_has_no_history():
    """When doc.history is None (pasted text), has_history must be False."""
    doc = NormalizedDoc(doc_id="t1", text="x" * 1000, history=None, source_type="paste")
    ev = ProcessEvidenceEngine().extract(doc)
    assert ev.has_history is False
    assert ev.paste_ratio == 0.0
    assert ev.largest_paste_chars == 0
    assert ev.total_edit_time_sec == 0
    assert ev.doc_length_chars == 1000


def test_typed_history_is_detected():
    """Spec example: 900 typed + 100 pasted, 600 s edit time."""
    hist = {
        "events": [
            {"type": "keystroke", "chars": 900, "t": 0},
            {"type": "paste", "chars": 100, "t": 60},
        ],
        "edit_time_sec": 600,
    }
    doc = NormalizedDoc(
        doc_id="t2", text="x" * 1000, history=hist, source_type="editor_integration"
    )
    ev = ProcessEvidenceEngine().extract(doc)
    assert ev.has_history is True
    assert 0.0 <= ev.paste_ratio <= 1.0
    assert ev.paste_ratio == pytest.approx(100 / 1000, abs=1e-9)
    assert ev.largest_paste_chars == 100
    assert ev.total_edit_time_sec == 600
    assert ev.doc_length_chars == 1000


# ── Sympathetic-user test ────────────────────────────────────────────

def test_sympathetic_user_paste_url_not_inflated():
    """
    A real human types 950 chars then pastes a 50-char URL/citation.
    paste_ratio should be 50/1000 = 0.05, NOT inflated to a scary number.
    This person is clearly writing their own work.
    """
    hist = {
        "events": [
            {"type": "keystroke", "chars": 200, "t": 0},
            {"type": "keystroke", "chars": 300, "t": 120},
            {"type": "keystroke", "chars": 450, "t": 300},
            {"type": "paste", "chars": 50, "t": 500},  # pasting a URL
        ],
        "edit_time_sec": 520,
    }
    doc = NormalizedDoc(
        doc_id="sympathetic", text="x" * 1000, history=hist,
        source_type="editor_integration",
    )
    ev = ProcessEvidenceEngine().extract(doc)
    assert ev.has_history is True
    assert ev.paste_ratio == pytest.approx(50 / 1000, abs=1e-9)
    assert ev.largest_paste_chars == 50
    assert ev.total_edit_time_sec == 520


# ── Edge case: empty events list ────────────────────────────────────

def test_empty_events_list():
    """
    History object exists but events list is empty.
    has_history should still be True (the history object *exists*),
    paste_ratio 0, no pastes.
    """
    hist = {"events": [], "edit_time_sec": 0}
    doc = NormalizedDoc(
        doc_id="empty-events", text="x" * 500, history=hist,
        source_type="editor_integration",
    )
    ev = ProcessEvidenceEngine().extract(doc)
    assert ev.has_history is True
    assert ev.paste_ratio == 0.0
    assert ev.largest_paste_chars == 0
    assert ev.total_edit_time_sec == 0
    assert ev.doc_length_chars == 500


# ── Edge case: keystroke-only (no paste at all) ─────────────────────

def test_keystroke_only_no_paste():
    """Pure typing, zero paste events."""
    hist = {
        "events": [
            {"type": "keystroke", "chars": 400, "t": 0},
            {"type": "keystroke", "chars": 600, "t": 120},
        ],
        "edit_time_sec": 300,
    }
    doc = NormalizedDoc(
        doc_id="typed-only", text="x" * 1000, history=hist,
        source_type="editor_integration",
    )
    ev = ProcessEvidenceEngine().extract(doc)
    assert ev.has_history is True
    assert ev.paste_ratio == 0.0
    assert ev.largest_paste_chars == 0
    assert ev.total_edit_time_sec == 300
    assert ev.doc_length_chars == 1000


# ── Edge case: doc_length_chars == 0 (empty doc) ────────────────────

def test_zero_length_doc():
    """
    An empty document with no text.
    doc_length_chars should be 0, paste_ratio should be 0.0
    (no division-by-zero crash).
    """
    doc = NormalizedDoc(doc_id="empty", text="", history=None, source_type="paste")
    ev = ProcessEvidenceEngine().extract(doc)
    assert ev.has_history is False
    assert ev.paste_ratio == 0.0
    assert ev.largest_paste_chars == 0
    assert ev.doc_length_chars == 0


def test_zero_length_doc_with_history():
    """Empty doc but history exists — edge case for division safety."""
    hist = {"events": [], "edit_time_sec": 0}
    doc = NormalizedDoc(
        doc_id="empty-hist", text="", history=hist,
        source_type="editor_integration",
    )
    ev = ProcessEvidenceEngine().extract(doc)
    assert ev.has_history is True
    assert ev.paste_ratio == 0.0
    assert ev.doc_length_chars == 0


# ── Edge case: 100% paste ───────────────────────────────────────────

def test_fully_pasted_with_history():
    """Everything was pasted, nothing typed."""
    hist = {
        "events": [{"type": "paste", "chars": 2000, "t": 0}],
        "edit_time_sec": 5,
    }
    doc = NormalizedDoc(
        doc_id="full-paste", text="x" * 2000, history=hist,
        source_type="editor_integration",
    )
    ev = ProcessEvidenceEngine().extract(doc)
    assert ev.has_history is True
    assert ev.paste_ratio == pytest.approx(1.0, abs=1e-9)
    assert ev.largest_paste_chars == 2000
    assert ev.total_edit_time_sec == 5
    assert ev.doc_length_chars == 2000


# ── Edge case: multiple pastes, largest is tracked ──────────────────

def test_multiple_pastes_largest_tracked():
    """Track the largest single paste event among several."""
    hist = {
        "events": [
            {"type": "keystroke", "chars": 200, "t": 0},
            {"type": "paste", "chars": 50, "t": 30},
            {"type": "paste", "chars": 300, "t": 60},
            {"type": "paste", "chars": 150, "t": 90},
            {"type": "keystroke", "chars": 300, "t": 120},
        ],
        "edit_time_sec": 180,
    }
    doc = NormalizedDoc(
        doc_id="multi-paste", text="x" * 1000, history=hist,
        source_type="editor_integration",
    )
    ev = ProcessEvidenceEngine().extract(doc)
    assert ev.has_history is True
    # Total pasted = 50 + 300 + 150 = 500
    assert ev.paste_ratio == pytest.approx(500 / 1000, abs=1e-9)
    assert ev.largest_paste_chars == 300
    assert ev.total_edit_time_sec == 180

"""
Tests for provenance.py — Agent E (Provenance Check).

Covers:
  - The spec-mandated test (absent by default).
  - Sympathetic user: "no watermark found" must NOT imply the text is human.
  - False-positive guard: text containing the literal word "watermark" must not trigger detection.
  - Various source types and edge cases.
"""

import pytest
from contracts import NormalizedDoc, ProvenanceSignal
from provenance import Provenance


# ── Spec-mandated test ──────────────────────────────────────────────

def test_absent_by_default():
    """Exact test from AGENT_E_provenance.md — must pass unchanged."""
    doc = NormalizedDoc(doc_id="t1", text="plain pasted text", source_type="paste")
    sig = Provenance().check(doc)
    assert isinstance(sig, ProvenanceSignal)
    assert sig.found is False
    assert sig.type is None


# ── Sympathetic-user test ───────────────────────────────────────────

def test_no_watermark_does_not_imply_human():
    """
    The most sympathetic user: a student submits their own hand-written essay.
    No watermark is present. The module MUST return found=False **only**.
    It must NOT set type to 'human_credential' or anything that implies
    the text is human-authored. Absence of a watermark proves nothing.
    """
    doc = NormalizedDoc(
        doc_id="sympathetic-1",
        text=(
            "Throughout history, societies have grappled with the tension between "
            "individual liberty and collective welfare. In this essay I argue that "
            "both values can coexist when institutions are designed with transparency."
        ),
        source_type="paste",
    )
    sig = Provenance().check(doc)
    assert sig.found is False
    assert sig.type is None  # NOT "human_credential" — absence proves nothing


# ── False-positive guard ────────────────────────────────────────────

def test_word_watermark_in_text_no_false_positive():
    """
    Text that happens to contain the word 'watermark' should NOT trigger
    a detection. The checker looks for actual watermark signals, not keywords.
    """
    doc = NormalizedDoc(
        doc_id="fp-1",
        text="This paper discusses the history of watermark technology in papermaking.",
        source_type="paste",
    )
    sig = Provenance().check(doc)
    assert sig.found is False
    assert sig.type is None


def test_word_synthid_in_text_no_false_positive():
    """Same guard for 'SynthID' appearing in normal academic discussion."""
    doc = NormalizedDoc(
        doc_id="fp-2",
        text="Google's SynthID-Text embeds statistical watermarks in LLM output.",
        source_type="paste",
    )
    sig = Provenance().check(doc)
    assert sig.found is False
    assert sig.type is None


# ── Source-type variations ──────────────────────────────────────────

def test_upload_source_type():
    """An uploaded document with no watermark should still return found=False."""
    doc = NormalizedDoc(doc_id="u1", text="uploaded essay content", source_type="upload")
    sig = Provenance().check(doc)
    assert sig.found is False
    assert sig.type is None


def test_editor_integration_source_type():
    """Editor-integration source type with history, still no watermark."""
    doc = NormalizedDoc(
        doc_id="e1",
        text="typed from scratch in the editor",
        source_type="editor_integration",
        history={
            "events": [{"type": "keystroke", "chars": 5, "t": 0}],
            "edit_time_sec": 60,
        },
    )
    sig = Provenance().check(doc)
    assert sig.found is False
    assert sig.type is None


# ── Edge cases ──────────────────────────────────────────────────────

def test_empty_text():
    """Empty text should not crash and should return found=False."""
    doc = NormalizedDoc(doc_id="empty", text="", source_type="paste")
    sig = Provenance().check(doc)
    assert sig.found is False
    assert sig.type is None


def test_very_long_text():
    """A very long document should still return promptly with found=False."""
    doc = NormalizedDoc(
        doc_id="long",
        text="word " * 100_000,
        source_type="paste",
    )
    sig = Provenance().check(doc)
    assert sig.found is False
    assert sig.type is None


def test_return_type_is_provenance_signal():
    """Ensure check() always returns a ProvenanceSignal instance."""
    doc = NormalizedDoc(doc_id="type-check", text="hello", source_type="paste")
    sig = Provenance().check(doc)
    assert type(sig) is ProvenanceSignal


def test_provenance_signal_only_has_found_and_type():
    """
    Guard: the stub must not sneak extra fields onto ProvenanceSignal
    beyond what contracts.py defines (found, type).
    """
    doc = NormalizedDoc(doc_id="fields", text="check fields", source_type="paste")
    sig = Provenance().check(doc)
    expected_fields = {"found", "type"}
    actual_fields = set(sig.__dataclass_fields__.keys())
    assert actual_fields == expected_fields


def test_multiple_calls_independent():
    """Calling check() twice should produce independent results."""
    checker = Provenance()
    doc_a = NormalizedDoc(doc_id="a", text="first", source_type="paste")
    doc_b = NormalizedDoc(doc_id="b", text="second", source_type="upload")
    sig_a = checker.check(doc_a)
    sig_b = checker.check(doc_b)
    assert sig_a is not sig_b
    assert sig_a.found is False
    assert sig_b.found is False

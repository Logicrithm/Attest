"""
test_statistical.py — Tests for Agent C's StatisticalSignal module.

Covers:
  - The spec-mandated "definition of done" test
  - The sympathetic user: genuinely human text must still get a valid
    calibrated signal with is_soft_signal=True (never a verdict)
  - Edge cases: empty sections, many sections, very short text,
    doc with no sections, long text, sections with empty text
"""

import pytest
from contracts import NormalizedDoc, Section, StatisticalSignal
from statistical import Statistical


# ── Spec-mandated test ──────────────────────────────────────────────
def test_returns_calibrated_soft_signal():
    """Exact test from AGENT_C_statistical.md — definition of done."""
    doc = NormalizedDoc(
        doc_id="t1",
        text="some text",
        sections=[Section("s1", "some text", (0, 9))],
    )
    sig = Statistical().score_text(doc)
    assert isinstance(sig, StatisticalSignal)
    assert 0.0 <= sig.doc_score <= 1.0
    assert sig.is_soft_signal is True
    assert len(sig.section_scores) == 1


# ── Sympathetic user test ───────────────────────────────────────────
def test_sympathetic_user_human_text_still_soft_signal():
    """A genuinely human essay must still produce a valid soft signal.

    The statistical scorer NEVER claims to be a verdict — even for text
    that is obviously human.  is_soft_signal must be True, doc_score
    must be calibrated 0-1, and section_scores must cover every section.
    """
    human_essay = (
        "When I was twelve, my grandmother taught me how to bake bread. "
        "The flour dusted her apron like snow, and the kitchen smelled of "
        "yeast and warmth. I remember kneading the dough until my arms ached, "
        "laughing when she said I was 'putting my soul into it.' Those Sunday "
        "mornings shaped who I am — patient, deliberate, a little stubborn. "
        "Even now, decades later, I still bake her recipe every winter."
    )
    sections = [
        Section("sec-1", human_essay[:len(human_essay) // 2],
                (0, len(human_essay) // 2)),
        Section("sec-2", human_essay[len(human_essay) // 2:],
                (len(human_essay) // 2, len(human_essay))),
    ]
    doc = NormalizedDoc(doc_id="human-1", text=human_essay, sections=sections)

    sig = Statistical().score_text(doc)

    assert isinstance(sig, StatisticalSignal)
    assert 0.0 <= sig.doc_score <= 1.0
    assert sig.is_soft_signal is True, (
        "Statistical signal must NEVER claim to be a verdict — "
        "is_soft_signal must always be True"
    )
    assert len(sig.section_scores) == 2
    for entry in sig.section_scores:
        assert "id" in entry
        assert "score" in entry
        assert 0.0 <= entry["score"] <= 1.0


# ── Edge case: no sections ──────────────────────────────────────────
def test_doc_with_no_sections():
    """Document with zero sections → section_scores should be empty list."""
    doc = NormalizedDoc(doc_id="empty-secs", text="hello world", sections=[])
    sig = Statistical().score_text(doc)

    assert isinstance(sig, StatisticalSignal)
    assert 0.0 <= sig.doc_score <= 1.0
    assert sig.is_soft_signal is True
    assert sig.section_scores == []


# ── Edge case: many sections ────────────────────────────────────────
def test_many_sections():
    """Ten sections → exactly ten section_scores entries."""
    text = "word " * 200
    sections = [
        Section(f"sec-{i+1}", text[i*20:(i+1)*20], (i*20, (i+1)*20))
        for i in range(10)
    ]
    doc = NormalizedDoc(doc_id="many", text=text, sections=sections)
    sig = Statistical().score_text(doc)

    assert len(sig.section_scores) == 10
    assert sig.is_soft_signal is True
    for entry in sig.section_scores:
        assert 0.0 <= entry["score"] <= 1.0


# ── Edge case: very short text ──────────────────────────────────────
def test_very_short_text():
    """Single character document — must not crash, score stays calibrated."""
    doc = NormalizedDoc(
        doc_id="tiny",
        text="A",
        sections=[Section("sec-1", "A", (0, 1))],
    )
    sig = Statistical().score_text(doc)

    assert 0.0 <= sig.doc_score <= 1.0
    assert sig.is_soft_signal is True
    assert len(sig.section_scores) == 1


# ── Edge case: section with empty text ──────────────────────────────
def test_section_with_empty_text():
    """Empty-string section — must not crash."""
    doc = NormalizedDoc(
        doc_id="blanksec",
        text="",
        sections=[Section("sec-1", "", (0, 0))],
    )
    sig = Statistical().score_text(doc)

    assert 0.0 <= sig.doc_score <= 1.0
    assert sig.is_soft_signal is True
    assert len(sig.section_scores) == 1


# ── Edge case: very long text ───────────────────────────────────────
def test_long_text():
    """Large document (50k chars) — must complete without error."""
    big_text = "The quick brown fox jumps over the lazy dog. " * 1200
    doc = NormalizedDoc(
        doc_id="long",
        text=big_text,
        sections=[Section("sec-1", big_text, (0, len(big_text)))],
    )
    sig = Statistical().score_text(doc)

    assert 0.0 <= sig.doc_score <= 1.0
    assert sig.is_soft_signal is True


# ── Contract: section_scores id must match section id ───────────────
def test_section_score_ids_match_section_ids():
    """Each section_scores entry id must correspond to a section id."""
    sections = [
        Section("sec-1", "first part", (0, 10)),
        Section("sec-2", "second part", (10, 21)),
        Section("sec-3", "third part", (21, 31)),
    ]
    doc = NormalizedDoc(
        doc_id="ids", text="first partsecond partthird part", sections=sections
    )
    sig = Statistical().score_text(doc)

    returned_ids = {e["id"] for e in sig.section_scores}
    expected_ids = {"sec-1", "sec-2", "sec-3"}
    assert returned_ids == expected_ids


# ── is_soft_signal must ALWAYS be True, even if overridden ──────────
def test_is_soft_signal_always_true():
    """The signal must never pretend to be a hard verdict."""
    doc = NormalizedDoc(
        doc_id="soft",
        text="anything",
        sections=[Section("sec-1", "anything", (0, 8))],
    )
    sig = Statistical().score_text(doc)
    assert sig.is_soft_signal is True

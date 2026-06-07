"""
test_ingest.py — Agent A acceptance tests.

Source: AGENT_A_ingest.md (definition of done) + edge-case coverage.
These must ALL be green before the manager signs off.
"""

import pytest
from contracts import NormalizedDoc, Section, EditHistory


# ── Tests from the spec ──────────────────────────────────────────────

def test_paste_has_no_history():
    """Spec test 1: pasted text → NormalizedDoc with history=None."""
    from ingest import Ingest

    doc = Ingest().ingest("Hello world. Second line.", "paste")
    assert isinstance(doc, NormalizedDoc)
    assert doc.source_type == "paste"
    assert doc.history is None
    assert len(doc.sections) >= 1
    assert doc.sections[0].char_range[0] == 0


def test_sections_cover_text():
    """Spec test 2: two paragraphs → two sections, each with text."""
    from ingest import Ingest

    doc = Ingest().ingest("Para one.\n\nPara two.", "paste")
    assert len(doc.sections) == 2
    assert all(s.text for s in doc.sections)


# ── Additional edge-case tests ───────────────────────────────────────

def test_section_ids_are_sequential():
    """Section IDs must be 'sec-1', 'sec-2', ... (1-indexed)."""
    from ingest import Ingest

    doc = Ingest().ingest("A.\n\nB.\n\nC.", "paste")
    assert [s.id for s in doc.sections] == ["sec-1", "sec-2", "sec-3"]


def test_char_ranges_are_correct():
    """Each section's char_range must map back to its text in the original doc."""
    from ingest import Ingest

    raw = "First paragraph.\n\nSecond paragraph."
    doc = Ingest().ingest(raw, "paste")
    for section in doc.sections:
        start, end = section.char_range
        assert raw[start:end] == section.text


def test_history_passthrough_for_editor_integration():
    """When history is provided with editor_integration, it passes through unchanged."""
    from ingest import Ingest

    history: EditHistory = {
        "events": [
            {"type": "keystroke", "chars": 50, "t": 0},
            {"type": "paste", "chars": 10, "t": 30},
        ],
        "edit_time_sec": 120,
    }
    doc = Ingest().ingest("Some edited text.", "editor_integration", history=history)
    assert doc.source_type == "editor_integration"
    assert doc.history is history  # exact same object, not a copy


def test_upload_source_type():
    """Upload source type is set correctly for plain text input."""
    from ingest import Ingest

    doc = Ingest().ingest("Uploaded content here.", "upload")
    assert doc.source_type == "upload"
    assert doc.history is None  # uploads without editor history have None


def test_single_paragraph_produces_one_section():
    """A single paragraph with no blank-line breaks → one section."""
    from ingest import Ingest

    doc = Ingest().ingest("Just one paragraph, no breaks.", "paste")
    assert len(doc.sections) == 1
    assert doc.sections[0].id == "sec-1"


def test_doc_id_is_set():
    """NormalizedDoc must have a non-empty doc_id."""
    from ingest import Ingest

    doc = Ingest().ingest("Test.", "paste")
    assert doc.doc_id  # truthy, non-empty string


def test_full_text_matches_input():
    """NormalizedDoc.text should contain the original input text."""
    from ingest import Ingest

    raw = "Hello world.\n\nSecond paragraph."
    doc = Ingest().ingest(raw, "paste")
    assert doc.text == raw

---
name: agent-a-ingest
description: Build the ingest + normalize module. Turns any input (paste, file upload, or editor payload) into a single NormalizedDoc object. This is the spine — everything downstream depends on it, so build it first.
role: EMPLOYEE — Ingest & Normalize
build_phase: SPINE (build first, before any parallel work)
---

# Agent A — Ingest & Normalize

## Mission
Take raw input and produce one clean `NormalizedDoc`. Nothing more.

## You must
- Import types from `contracts.py`. Do NOT edit that file.
- Implement the `Ingestor` interface: `ingest(raw_input, source_type, history=None) -> NormalizedDoc`.
- Support three `source_type` values: `"paste"`, `"upload"`, `"editor_integration"`.
- For uploads: parse `.txt`, `.docx` (python-docx), `.pdf` (pdf text extraction).
- Split text into `Section` objects by paragraph/heading, with correct `char_range`.
- **Section IDs (frozen):** use sequential, 1-indexed strings: `"sec-1"`, `"sec-2"`, ... Stable within a document, debuggable. Do NOT use UUIDs or text hashes (hashes collide on identical paragraphs and break the heatmap when text changes).
- Pass through the `history` payload unchanged when present; set it to `None` for pastes. For `source_type="editor_integration"`, `history` MUST match the frozen `EditHistory` schema in `contracts.py` (`events: [{type, chars, t}]`, `edit_time_sec`).

## You must NOT
- Score, judge, or detect anything. That is other agents' job.
- Invent history. Pasted text has `history=None` and `source_type="paste"`. Never fabricate it.
- Change any field name or type in `contracts.py`.

## Inputs / Outputs
- In: `raw_input` (bytes for files, str for text), `source_type`, optional `history` dict.
- Out: a populated `NormalizedDoc`.

## Definition of done — the test you must pass
```python
from contracts import NormalizedDoc
from ingest import Ingest  # your class

def test_paste_has_no_history():
    doc = Ingest().ingest("Hello world. Second line.", "paste")
    assert isinstance(doc, NormalizedDoc)
    assert doc.source_type == "paste"
    assert doc.history is None
    assert len(doc.sections) >= 1
    assert doc.sections[0].char_range[0] == 0

def test_sections_cover_text():
    doc = Ingest().ingest("Para one.\n\nPara two.", "paste")
    assert len(doc.sections) == 2
    assert all(s.text for s in doc.sections)
```

If both pass and the manager approves, you are done. If you think a contract field is wrong, stop and ask the manager.
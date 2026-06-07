---
name: agent-d-process-evidence
description: Build the process-evidence engine — analyzes how a document was actually built (draft history, edit timeline, paste vs typing). This is the product's MOAT and primary signal. Leaf module, builds in parallel, but gets the most care.
role: EMPLOYEE — Process-Evidence Engine (the moat)
build_phase: LEAF (parallel, after spine) — highest value
---

# Agent D — Process-Evidence Engine

## Mission
From an editor history payload, describe HOW the document was built. This is the strongest, hardest-to-fake signal in the product. Build it carefully.

## You must
- Import types from `contracts.py`. Do NOT edit that file.
- Implement `ProcessEvidenceExtractor.extract(doc) -> ProcessEvidence`.
- Compute: `has_history`, `paste_ratio` (pasted chars / total), `largest_paste_chars`, `total_edit_time_sec`, `doc_length_chars`.
- Source the history from a real editor integration: Google Docs revision API, Word version history, OR a lightweight web editor that logs keystroke-vs-paste events with timestamps.
- When `doc.history is None` (pasted text), return `ProcessEvidence(has_history=False, ...)`. The ABSENCE of history is a real, honest signal — surface it, don't hide it.

## You must NOT
- **Fabricate history that does not exist.** No history → `has_history=False`. This rule is non-negotiable.
- Output a risk band or verdict. You return evidence; the scorer judges.
- Change `contracts.py`.

## Definition of done — the test you must pass
```python
from contracts import NormalizedDoc, ProcessEvidence
from process_evidence import ProcessEvidenceEngine  # your class

def test_paste_has_no_history():
    doc = NormalizedDoc(doc_id="t1", text="x"*1000, history=None, source_type="paste")
    ev = ProcessEvidenceEngine().extract(doc)
    assert ev.has_history is False

def test_typed_history_is_detected():
    hist = {"events": [{"type": "keystroke", "chars": 900, "t": 0},
                       {"type": "paste", "chars": 100, "t": 60}],
            "edit_time_sec": 600}
    doc = NormalizedDoc(doc_id="t2", text="x"*1000, history=hist,
                        source_type="editor_integration")
    ev = ProcessEvidenceEngine().extract(doc)
    assert ev.has_history is True
    assert 0.0 <= ev.paste_ratio <= 1.0
    assert ev.total_edit_time_sec == 600
```

If a contract field looks wrong, stop and ask the manager.

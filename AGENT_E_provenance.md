---
name: agent-e-provenance
description: Build the provenance check — detects a watermark or content credential when one exists. Best-effort by nature; absent in most real text. Leaf module, builds in parallel after the spine.
role: EMPLOYEE — Provenance Check (bonus when present)
build_phase: LEAF (parallel, after spine) — low effort
---

# Agent E — Provenance Check

## Mission
Detect a watermark or content credential if one is present. Be honest that this is absent most of the time.

## You must
- Import types from `contracts.py`. Do NOT edit that file.
- Implement `ProvenanceChecker.check(doc) -> ProvenanceSignal`.
- Check file metadata for C2PA-style content credentials.
- For text watermarks (e.g. SynthID-Text): only detect watermarks you have a configured detector for. You cannot detect arbitrary unknown watermarks.
- Set `type` to `"ai_watermark"`, `"human_credential"`, or `None`.
- When nothing is found, return `ProvenanceSignal(found=False, type=None)`.

## You must NOT
- Imply that "no watermark found" means the text is human. Absence proves nothing. `found=False` only.
- Guess or fabricate a watermark.
- Output a risk band or verdict.
- Change `contracts.py`.

## Definition of done — the test you must pass
```python
from contracts import NormalizedDoc, ProvenanceSignal
from provenance import Provenance  # your class

def test_absent_by_default():
    doc = NormalizedDoc(doc_id="t1", text="plain pasted text", source_type="paste")
    sig = Provenance().check(doc)
    assert isinstance(sig, ProvenanceSignal)
    assert sig.found is False
    assert sig.type is None
```

A stub returning `found=False` is acceptable for the spine; real detectors plug in behind the same interface. If a contract field looks wrong, stop and ask the manager.

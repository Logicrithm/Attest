---
name: agent-b-scoring-api
description: Build the calibration + scoring module and the /analyze API endpoint. Combines the three signal tiers into one calibrated risk band using the fixed weighting rule. This is the spine — build it second, using stub signals, before the real signal agents run.
role: EMPLOYEE — Scoring & API
build_phase: SPINE (build second, with stub signals)
---

# Agent B — Scoring & API

## Mission
Turn three signal objects into one `ScoreResult`, and expose it at `POST /analyze`.

## You must
- Import types from `contracts.py`. Do NOT edit that file.
- Implement the `Scorer` interface exactly per this weighting rule (this rule is the product, do not change it):
  1. **Provenance dominates.** `ai_watermark` found → `very_high`. `human_credential` found → `low`. Return immediately.
  2. **Else process evidence sets the base band.** Strong, consistent edit history (low paste ratio, real edit time) → lower band. No history + large paste → higher band. No history alone means "unverifiable," not top band.
  3. **Statistical score is a tie-breaker only.** It may move the band by AT MOST one step. It never decides a band alone.
  4. **Calibrate before display.** Never return a raw probability as the answer.
- Keep the `Scorer` PURE: it takes three signal objects and returns a `ScoreResult`. No I/O, no framework code. (Its test depends on this.)
- Build `POST /analyze` as a thin ORCHESTRATION layer around the pure Scorer. It accepts raw input (text or file ref + optional history + source_type), then: calls the Ingestor (Agent A) -> passes the `NormalizedDoc` to the three signal providers (Agents C, D, E) -> passes their signals to the Scorer -> returns `ScoreResult` as JSON. During the spine build, inject STUB providers for C/D/E so the pipe runs before they exist (use dependency injection, not hard-coded calls).
- **Serialization decision (frozen):** `contracts.py` stays plain dataclasses — it is the framework-agnostic domain contract and all agents depend on it. Define Pydantic models ONLY at the API boundary, inside Agent B: a `pydantic` `AnalyzeRequest` for the incoming body, and serialize the `ScoreResult` dataclass to JSON for the response. Convert dataclass<->pydantic at that boundary. Do NOT pydantic-ify `contracts.py`.
- Always include the `statement` field unchanged.
- For the spine build, accept STUB signal inputs so the pipe runs before Agents C/D/E exist.

## You must NOT
- Output a raw model score, a percentage verdict, or a bare "AI/human" label anywhere.
- Let the statistical signal move the band more than one step.
- Change `contracts.py`.

## Definition of done — the test you must pass
```python
from contracts import ProvenanceSignal, ProcessEvidence, StatisticalSignal
from scoring import Score  # your class

def test_watermark_dominates():
    r = Score().score(ProvenanceSignal(True, "ai_watermark"),
                       ProcessEvidence(has_history=True, paste_ratio=0.0),
                       StatisticalSignal(doc_score=0.0))
    assert r.risk_band == "very_high"

def test_history_overrides_soft_signal():
    # genuine history + HIGH statistical score must NOT reach very_high
    r = Score().score(ProvenanceSignal(False),
                       ProcessEvidence(has_history=True, paste_ratio=0.1,
                                       total_edit_time_sec=1800, largest_paste_chars=200),
                       StatisticalSignal(doc_score=0.9))
    assert r.risk_band in ("low", "mixed")  # one-step nudge only

def test_statement_present():
    r = Score().score(ProvenanceSignal(False), ProcessEvidence(), StatisticalSignal())
    assert r.statement == "This is a risk assessment, not proof."
```

A reference implementation of the scoring logic already exists (`scoring.py` in the project) — use it as your starting point. If a contract field looks wrong, stop and ask the manager.

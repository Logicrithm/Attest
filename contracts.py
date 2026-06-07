"""
contracts.py — FROZEN INTERFACES (manager-owned, single source of truth).

Every agent imports from this file and may NOT change it. If a change is
needed, it goes through the manager (you), not an agent. This is what lets
agents build in parallel without colliding.

Author of changes: manager only.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Optional, Protocol, TypedDict


# ---------- Risk bands ----------
class RiskBand(IntEnum):
    LOW = 0
    MIXED = 1
    HIGH = 2
    VERY_HIGH = 3

    @property
    def label(self) -> str:
        return {0: "low", 1: "mixed", 2: "high", 3: "very_high"}[self.value]


# ---------- Normalized document (output of the ingest agent) ----------
@dataclass
class Section:
    id: str                                      # convention: "sec-1", "sec-2", ... (1-indexed, stable within a doc)
    text: str
    char_range: tuple[int, int]


# Formal edit-history schema (the A -> D seam). Agent A produces this shape
# for source_type="editor_integration"; Agent D consumes it. Frozen.
class EditEvent(TypedDict):
    type: str                                    # "keystroke" | "paste"
    chars: int                                   # characters added by this event
    t: int                                       # seconds from the start of editing


class EditHistory(TypedDict):
    events: list[EditEvent]
    edit_time_sec: int                           # total active editing time


@dataclass
class NormalizedDoc:
    doc_id: str
    text: str
    sections: list[Section] = field(default_factory=list)
    history: Optional[EditHistory] = None        # formal schema above, or None for pastes
    source_type: str = "paste"                   # "paste" | "upload" | "editor_integration"


# ---------- Signal objects (one per signal agent) ----------
@dataclass
class ProvenanceSignal:                          # Tier 2
    found: bool = False
    type: Optional[str] = None                   # "ai_watermark" | "human_credential" | None


@dataclass
class ProcessEvidence:                            # Tier 1 (the moat)
    has_history: bool = False
    paste_ratio: float = 0.0
    largest_paste_chars: int = 0
    total_edit_time_sec: int = 0
    doc_length_chars: int = 1


@dataclass
class StatisticalSignal:                          # Tier 3 (soft)
    doc_score: float = 0.0                        # 0.0–1.0 calibrated model-likeness
    section_scores: list[dict] = field(default_factory=list)  # [{"id":..., "score":...}]
    is_soft_signal: bool = True


# ---------- Final output (returned by /analyze) ----------
@dataclass
class ScoreResult:
    risk_band: str                                # RiskBand.label value
    confidence: float
    reasons: list[str] = field(default_factory=list)
    label_guess: str = "unknown"
    statement: str = "This is a risk assessment, not proof."


# ---------- Module interfaces (each agent implements ONE) ----------
class Ingestor(Protocol):
    def ingest(self, raw_input: bytes | str, source_type: str,
               history: Optional[dict] = None) -> NormalizedDoc: ...

class StatisticalScorer(Protocol):
    def score_text(self, doc: NormalizedDoc) -> StatisticalSignal: ...

class ProvenanceChecker(Protocol):
    def check(self, doc: NormalizedDoc) -> ProvenanceSignal: ...

class ProcessEvidenceExtractor(Protocol):
    def extract(self, doc: NormalizedDoc) -> ProcessEvidence: ...

class Scorer(Protocol):
    def score(self, provenance: ProvenanceSignal, process: ProcessEvidence,
              statistical: StatisticalSignal) -> ScoreResult: ...
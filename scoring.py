"""
scoring.py — Agent B: Scoring & Calibration  (CORRECTED, manager-reviewed).

Combines three signal tiers into one calibrated ScoreResult.
contracts.py is READ-ONLY; this module imports from it and never modifies it.

WEIGHTING RULE (the product — do not change without manager approval):

  1. Provenance dominates (hard evidence):
       ai_watermark      -> VERY_HIGH   (return immediately)
       human_credential  -> LOW         (return immediately)
       unknown type      -> MIXED, low confidence (informational only)

  2. Process evidence sets the base band:
       genuine history (low paste + real edit time) -> LOW   (clearable)
       moderate history                             -> MIXED
       mostly pasted OR one very large paste        -> HIGH
       NO history                                   -> MIXED  (unverifiable = uncertain, NOT suspicious)

  3. Statistical signal is a SOFT tie-breaker only:
       moves the band by AT MOST one step; never decides a band alone.

  4. Evidence floors/caps (the two false-positive guardrails, symmetric):
       - VERY_HIGH is reachable ONLY via provenance (watermark).
         Without provenance the band is CAPPED at HIGH.
       - LOW is reachable ONLY via real positive evidence
         (genuine edit history or a human credential).
         Otherwise the band is FLOORED at MIXED.
       => Soft signals can never produce either extreme verdict.

Manager decisions recorded here (reversible, but change deliberately):
  - "No history" -> MIXED (was HIGH). Absence of evidence is not evidence of AI.
  - LOW floor added to mirror the VERY_HIGH cap.
  - largest_paste_chars now used to catch a single large pasted block.
  - label_guess populated with hedged labels (was hardcoded "unknown").
"""

from __future__ import annotations

from contracts import (
    ProcessEvidence,
    ProvenanceSignal,
    RiskBand,
    ScoreResult,
    StatisticalSignal,
)

_STATEMENT = "This is a risk assessment, not proof."

# Hedged labels per band. Deliberately tentative — never asserted as a verdict.
_LABEL_BY_BAND = {
    RiskBand.LOW: "likely human-written",
    RiskBand.MIXED: "mixed or unclear",
    RiskBand.HIGH: "possibly AI-assisted or heavily-edited AI",
    RiskBand.VERY_HIGH: "AI-generated (watermarked)",
}


class Score:
    """Implements the Scorer protocol from contracts.py."""

    # ── Thresholds (tunable, but changes need manager approval) ──────
    _PASTE_RATIO_LOW = 0.3        # below this = low paste (strong-history candidate)
    _PASTE_RATIO_HIGH = 0.6       # at/above this = mostly pasted
    _MIN_EDIT_TIME_SEC = 30       # minimum sustained editing to count as "genuine" (lowered from 180s to accommodate short typing)
    _LARGE_PASTE_FRACTION = 0.5   # a single paste larger than half the doc is "large"
    _STAT_NUDGE_UP = 0.7          # doc_score >= this -> nudge up one step
    _STAT_NUDGE_DOWN = 0.3        # doc_score <= this -> nudge down one step

    # ── Main entry point ─────────────────────────────────────────────
    def score(
        self,
        provenance: ProvenanceSignal,
        process: ProcessEvidence,
        statistical: StatisticalSignal,
    ) -> ScoreResult:
        # STEP 1: provenance dominates.
        if provenance.found:
            return self._provenance_result(provenance)

        # STEP 2: base band + whether LOW is allowed (real positive evidence).
        base_band, reasons, base_conf, low_allowed = self._base_from_process(process)

        # STEP 3: soft statistical nudge (±1 step).
        nudged, nudge_direction = self._apply_statistical_nudge(base_band, statistical)

        # STEP 4: floors/caps. No provenance here, so cap at HIGH.
        # Floor at LOW only if real positive evidence exists, else MIXED.
        floor = RiskBand.LOW if low_allowed else RiskBand.MIXED
        final_band = self._clamp(nudged, floor, RiskBand.HIGH)

        # Only show the nudge reason if the band actually moved.
        # If the floor/cap cancelled it, explain why instead.
        if nudge_direction != 0:
            if final_band != base_band:
                # Nudge took effect
                direction_word = "up" if nudge_direction > 0 else "down"
                reasons.append(
                    f"Statistical model-likeness {direction_word} (soft signal — nudged {direction_word} one step)"
                )
            elif nudge_direction < 0 and final_band == RiskBand.MIXED and not low_allowed:
                # Nudge down was cancelled by the MIXED floor
                reasons.append(
                    "Statistical model-likeness low (soft signal), but floored at mixed "
                    "— unverifiable origin can't be cleared by soft signal alone"
                )
            elif nudge_direction > 0 and final_band == RiskBand.HIGH:
                # Nudge up was cancelled by the HIGH cap
                reasons.append(
                    "Statistical model-likeness elevated (soft signal), but capped at high "
                    "— only provenance can reach very high"
                )

        confidence = self._calibrate_confidence(base_conf, process, statistical)

        return ScoreResult(
            risk_band=final_band.label,
            confidence=round(confidence, 2),
            reasons=reasons,
            label_guess=_LABEL_BY_BAND[final_band],
            statement=_STATEMENT,
        )

    # ── Provenance-dominated result ──────────────────────────────────
    def _provenance_result(self, p: ProvenanceSignal) -> ScoreResult:
        if p.type == "ai_watermark":
            return ScoreResult(RiskBand.VERY_HIGH.label, 0.95,
                               ["AI watermark detected in document metadata"],
                               "AI-generated (watermarked)", _STATEMENT)
        if p.type == "human_credential":
            return ScoreResult(RiskBand.LOW.label, 0.90,
                               ["Human content credential verified"],
                               "verified human origin", _STATEMENT)
        # found but unrecognized -> informational only, do not dominate
        return ScoreResult(RiskBand.MIXED.label, 0.50,
                           ["Unrecognized provenance signal found"],
                           "mixed or unclear", _STATEMENT)

    # ── Base band from process evidence ──────────────────────────────
    def _base_from_process(
        self, process: ProcessEvidence
    ) -> tuple[RiskBand, list[str], float, bool]:
        """Returns (band, reasons, base_confidence, low_allowed)."""
        if not process.has_history:
            # Unverifiable = uncertain, NOT suspicious. Cannot be cleared to LOW.
            return (RiskBand.MIXED,
                    ["No edit history available — origin unverifiable (treated as uncertain)"],
                    0.45, False)

        # History present. Check for a single large pasted block first.
        doc_len = max(process.doc_length_chars, 1)
        large_paste = process.largest_paste_chars / doc_len >= self._LARGE_PASTE_FRACTION

        genuine = (
            process.paste_ratio < self._PASTE_RATIO_LOW
            and process.total_edit_time_sec >= self._MIN_EDIT_TIME_SEC
            and not large_paste
        )
        if genuine:
            return (RiskBand.LOW,
                    ["Edit history shows consistent typing, low paste ratio, "
                     "and a sustained editing session"],
                    0.80, True)

        if large_paste:
            return (RiskBand.HIGH,
                    ["A single large block was pasted into the document"],
                    0.65, False)

        if process.paste_ratio >= self._PASTE_RATIO_HIGH:
            return (RiskBand.HIGH,
                    ["Edit history shows predominantly pasted content"],
                    0.65, False)

        return (RiskBand.MIXED,
                ["Edit history present but with moderate paste activity"],
                0.60, False)

    # ── Statistical nudge ────────────────────────────────────────────
    def _apply_statistical_nudge(
        self, base_band: RiskBand, statistical: StatisticalSignal
    ) -> tuple[RiskBand, int]:
        """Returns (nudged_band, direction).  direction: +1, -1, or 0."""
        if statistical.doc_score >= self._STAT_NUDGE_UP:
            nudged = RiskBand(base_band.value + 1) if base_band.value < 3 else base_band
            return nudged, +1
        if statistical.doc_score <= self._STAT_NUDGE_DOWN:
            nudged = RiskBand(base_band.value - 1) if base_band.value > 0 else base_band
            return nudged, -1
        return base_band, 0

    # ── Helpers ──────────────────────────────────────────────────────
    @staticmethod
    def _clamp(band: RiskBand, floor: RiskBand, cap: RiskBand) -> RiskBand:
        return RiskBand(max(floor.value, min(cap.value, band.value)))

    def _calibrate_confidence(
        self, base: float, process: ProcessEvidence, statistical: StatisticalSignal
    ) -> float:
        c = base
        # More confident when the soft signal agrees with the process direction.
        if process.has_history and statistical.doc_score <= self._STAT_NUDGE_DOWN:
            c += 0.1
        elif not process.has_history and statistical.doc_score >= self._STAT_NUDGE_UP:
            c += 0.1
        return min(1.0, c)

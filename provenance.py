"""
provenance.py — Provenance Check module (Agent E).

Detects watermarks or content credentials when they exist.
Phase 1 stub: always returns found=False since no real detector
(C2PA, SynthID-Text) is configured yet. Real detectors plug in
behind the same interface later.

IMPORTANT: "No watermark found" does NOT mean the text is human.
Absence proves nothing. found=False only.
"""

from __future__ import annotations

from contracts import NormalizedDoc, ProvenanceSignal


class Provenance:
    """
    Implements the ProvenanceChecker protocol from contracts.py.

    check(doc) -> ProvenanceSignal
        Inspects a NormalizedDoc for known watermarks or content
        credentials.  Returns ProvenanceSignal with found=True and
        the appropriate type when a detector fires, or found=False
        with type=None when nothing is detected.

    Phase 1 (stub):
        No detectors are configured, so every call returns
        ProvenanceSignal(found=False, type=None).
    """

    def check(self, doc: NormalizedDoc) -> ProvenanceSignal:
        """
        Check *doc* for watermarks or content credentials.

        Returns
        -------
        ProvenanceSignal
            found=True  + type="ai_watermark"      when an AI watermark is detected.
            found=True  + type="human_credential"   when a content credential is found.
            found=False + type=None                  when nothing is detected.

        Note: found=False does NOT imply the text is human-authored.
        """
        # Phase 1: no real detectors wired up yet.
        # Future hooks:
        #   1. C2PA content-credential check (file metadata).
        #   2. SynthID-Text statistical watermark detector.
        return ProvenanceSignal(found=False, type=None)

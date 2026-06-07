"""
process_evidence.py — Process-Evidence Engine (Agent D).

Analyses HOW a document was built by examining its edit history.
This is the product's MOAT: the strongest, hardest-to-fake signal.

Returns raw evidence only — never a risk band or verdict.
"""

from __future__ import annotations

from contracts import NormalizedDoc, ProcessEvidence


class ProcessEvidenceEngine:
    """Implements ProcessEvidenceExtractor.extract(doc) -> ProcessEvidence."""

    def extract(self, doc: NormalizedDoc) -> ProcessEvidence:
        """
        Extract process evidence from *doc*.

        When ``doc.history`` is ``None`` (e.g. pasted text), the absence of
        history is itself a meaningful signal — we surface it honestly as
        ``has_history=False``.

        When history *is* present, we compute:
        - ``paste_ratio``: pasted chars / doc_length_chars (0 when doc is empty)
        - ``largest_paste_chars``: the single biggest paste event
        - ``total_edit_time_sec``: total active editing time
        - ``doc_length_chars``: len(doc.text)
        """
        doc_length = len(doc.text)

        # ── No history path ──────────────────────────────────────────
        if doc.history is None:
            return ProcessEvidence(
                has_history=False,
                paste_ratio=0.0,
                largest_paste_chars=0,
                total_edit_time_sec=0,
                doc_length_chars=doc_length,
            )

        # ── History exists ───────────────────────────────────────────
        events = doc.history.get("events", [])
        edit_time_sec: int = doc.history.get("edit_time_sec", 0)

        total_pasted = 0
        largest_paste = 0

        for ev in events:
            if ev["type"] == "paste":
                chars = ev["chars"]
                total_pasted += chars
                if chars > largest_paste:
                    largest_paste = chars

        # Avoid division by zero when the document is empty.
        if doc_length > 0:
            paste_ratio = total_pasted / doc_length
        else:
            paste_ratio = 0.0

        return ProcessEvidence(
            has_history=True,
            paste_ratio=paste_ratio,
            largest_paste_chars=largest_paste,
            total_edit_time_sec=edit_time_sec,
            doc_length_chars=doc_length,
        )

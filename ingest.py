"""
ingest.py — Agent A: Ingest & Normalize.

Takes raw input and produces one clean NormalizedDoc. Nothing more.
Supports source_type: "paste", "upload", "editor_integration".

contracts.py is READ-ONLY. This module imports from it and never modifies it.
"""

from __future__ import annotations

import uuid
from typing import Optional

from contracts import EditHistory, NormalizedDoc, Section


class Ingest:
    """Implements the Ingestor protocol from contracts.py."""

    def ingest(
        self,
        raw_input: bytes | str,
        source_type: str,
        history: Optional[EditHistory] = None,
    ) -> NormalizedDoc:
        """
        Convert raw input into a NormalizedDoc.

        Args:
            raw_input:   str for pastes/editor text, bytes for file uploads.
            source_type: "paste" | "upload" | "editor_integration".
            history:     EditHistory dict for editor_integration, else None.

        Returns:
            A populated NormalizedDoc with sections split by paragraph.
        """
        text = self._extract_text(raw_input, source_type)

        # Pastes never have history, even if one is accidentally provided.
        if source_type == "paste":
            history = None

        sections = self._split_sections(text)

        return NormalizedDoc(
            doc_id=uuid.uuid4().hex[:12],
            text=text,
            sections=sections,
            history=history,
            source_type=source_type,
        )

    # ── Private helpers ──────────────────────────────────────────────

    def _extract_text(self, raw_input: bytes | str, source_type: str) -> str:
        """
        Turn raw_input into a plain string.

        For uploads, dispatches to the appropriate file parser based on
        content. For pastes and editor_integration, the input is already a
        string.
        """
        if isinstance(raw_input, str):
            return raw_input

        # bytes → file upload
        if source_type == "upload":
            return self._parse_uploaded_bytes(raw_input)

        # Fallback: decode bytes as UTF-8
        return raw_input.decode("utf-8", errors="replace")

    def _parse_uploaded_bytes(self, data: bytes) -> str:
        """
        Attempt to parse uploaded file bytes.

        Supports:
          - .txt  (plain UTF-8)
          - .docx (via python-docx)
          - .pdf  (via PyPDF2 / pdfplumber as available)

        Falls back to UTF-8 decoding if no parser matches.
        """
        # Try DOCX (ZIP with [Content_Types].xml)
        if data[:4] == b"PK\x03\x04":
            return self._parse_docx(data)

        # Try PDF (starts with %PDF)
        if data[:5] == b"%PDF-":
            return self._parse_pdf(data)

        # Default: plain text
        return data.decode("utf-8", errors="replace")

    def _parse_docx(self, data: bytes) -> str:
        """Extract text from a .docx file."""
        import io

        try:
            import docx  # python-docx
        except ImportError:
            raise ImportError(
                "python-docx is required for .docx uploads. "
                "Install it with: pip install python-docx"
            )

        doc = docx.Document(io.BytesIO(data))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n\n".join(paragraphs)

    def _parse_pdf(self, data: bytes) -> str:
        """Extract text from a PDF file."""
        import io

        # Try pdfplumber first (better text extraction), fall back to PyPDF2
        try:
            import pdfplumber

            with pdfplumber.open(io.BytesIO(data)) as pdf:
                pages = [page.extract_text() or "" for page in pdf.pages]
            return "\n\n".join(p for p in pages if p.strip())
        except ImportError:
            pass

        try:
            import PyPDF2

            reader = PyPDF2.PdfReader(io.BytesIO(data))
            pages = [page.extract_text() or "" for page in reader.pages]
            return "\n\n".join(p for p in pages if p.strip())
        except ImportError:
            raise ImportError(
                "A PDF library is required for .pdf uploads. "
                "Install one with: pip install pdfplumber  OR  pip install PyPDF2"
            )

    def _split_sections(self, text: str) -> list[Section]:
        """
        Split text into Section objects by blank-line boundaries.

        Section IDs are sequential, 1-indexed strings: "sec-1", "sec-2", ...
        Each section's char_range maps exactly to its position in the
        original text.
        """
        sections: list[Section] = []
        paragraphs = text.split("\n\n")

        cursor = 0
        index = 1

        for para in paragraphs:
            stripped = para.strip()
            if not stripped:
                # Skip empty segments, but advance cursor past the separator
                cursor += len(para) + 2  # +2 for the "\n\n" separator
                continue

            # Find the actual start position of this paragraph in the original text
            start = text.index(para, cursor)
            end = start + len(para)

            sections.append(
                Section(
                    id=f"sec-{index}",
                    text=para,
                    char_range=(start, end),
                )
            )
            index += 1
            cursor = end

        return sections

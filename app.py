"""
app.py — FastAPI /analyze endpoint (the orchestrator).

This is a thin orchestrator, NOT the judgment code. It:
  1. Accepts raw input via a Pydantic request model (API boundary).
  2. Runs it through the Ingestor (Agent A).
  3. Runs the three REAL signal providers (Agents C, D, E).
  4. Passes signals to the pure Scorer (Agent B).
  5. Returns the ScoreResult as JSON.

Pydantic stays at the API boundary only. contracts.py is never modified.
The Scorer is pure and tested separately in test_scoring.py.
"""

from __future__ import annotations

import dataclasses
from typing import Optional

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from ingest import Ingest
from scoring import Score
from statistical import Statistical
from process_evidence import ProcessEvidenceEngine
from provenance import Provenance
import io


# ── Pydantic request model (API boundary ONLY) ──────────────────────

class AnalyzeRequest(BaseModel):
    """
    The public API input shape. Pydantic handles validation here;
    internally we work with contracts.py dataclasses.
    """
    text: str
    source_type: str = "paste"
    history: Optional[dict] = None  # EditHistory shape when present


# ── Pydantic response model (API boundary ONLY) ─────────────────────

class AnalyzeResponse(BaseModel):
    """
    The public API output shape. Enriches the core ScoreResult with
    signal details for the dashboard.
    """
    risk_band: str
    confidence: float
    reasons: list[str]
    label_guess: str
    statement: str
    section_scores: list[dict]
    provenance: dict
    process_evidence: dict


# ── App setup ────────────────────────────────────────────────────────

app = FastAPI(
    title="Attest — Authorship Risk Assessment",
    description="Risk assessment for document authorship. Not proof.",
    version="0.2.0",
)

# CORS — the React dashboard (Agent F) will call this from localhost
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tightened in production
    allow_methods=["*"],
    allow_headers=["*"],
)

# Wire up real modules (no more stubs)
_ingestor = Ingest()
_scorer = Score()
_statistical = Statistical()
_provenance = Provenance()
_process_evidence = ProcessEvidenceEngine()


# ── Endpoints ────────────────────────────────────────────────────────

@app.post("/extract")
async def extract_text(file: UploadFile = File(...)) -> dict:
    """
    Extracts plain text from uploaded files (.docx, .pdf, .txt)
    so the dashboard can preview the actual text instead of raw bytes.
    """
    filename = file.filename.lower()
    content = await file.read()
    
    try:
        if filename.endswith(".txt"):
            text = content.decode("utf-8")
        elif filename.endswith(".docx"):
            import docx
            doc = docx.Document(io.BytesIO(content))
            text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        elif filename.endswith(".pdf"):
            import PyPDF2
            pdf = PyPDF2.PdfReader(io.BytesIO(content))
            text = "\n".join([page.extract_text() for page in pdf.pages if page.extract_text()])
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format. Please upload .txt, .docx, or .pdf.")
            
        return {"text": text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to extract text: {str(e)}")

from fastapi import HTTPException

@app.post("/analyze", response_model=AnalyzeResponse)
def analyze(request: AnalyzeRequest) -> AnalyzeResponse:
    """
    Full pipeline: raw input → NormalizedDoc → three signals → ScoreResult.

    This is the thin orchestrator. The judgment logic lives in scoring.py
    and is tested independently.
    """
    # 0. Basic Validation
    if not request.text or not request.text.strip():
        raise HTTPException(status_code=400, detail="Document text cannot be empty or only whitespace.")
    if len(request.text) > 100000:
        raise HTTPException(status_code=400, detail="Document exceeds maximum supported length (100,000 characters).")
        
    # Language check (English only)
    try:
        from langdetect import detect
        if detect(request.text) != 'en':
            raise HTTPException(status_code=400, detail="Unsupported language. Currently, only English text is supported.")
    except Exception as e:
        if isinstance(e, HTTPException):
            raise
        # If langdetect fails to detect (e.g. just numbers/gibberish), let it pass to ingestion or reject
        pass

    # 1. Ingest
    doc = _ingestor.ingest(
        raw_input=request.text,
        source_type=request.source_type,
        history=request.history,
    )

    # 2. Run signal providers
    stat_signal = _statistical.score_text(doc)
    prov_signal = _provenance.check(doc)
    proc_signal = _process_evidence.extract(doc)

    # 3. Score
    result = _scorer.score(prov_signal, proc_signal, stat_signal)

    # 4. Return as Pydantic model (dataclass → API shape)
    return AnalyzeResponse(
        risk_band=result.risk_band,
        confidence=result.confidence,
        reasons=result.reasons,
        label_guess=result.label_guess,
        statement=result.statement,
        section_scores=stat_signal.section_scores,
        provenance=dataclasses.asdict(prov_signal),
        process_evidence=dataclasses.asdict(proc_signal),
    )

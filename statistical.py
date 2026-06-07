"""
statistical.py — Statistical AI-likeness signal (Agent C / Tier 3).

Phase 1 STUB:  Uses lightweight heuristics (sentence-length variance,
vocabulary richness, repetition) to produce a *calibrated* 0.0–1.0 score.
The interface mirrors `StatisticalScorer` from contracts.py so the real
Fast-DetectGPT wrapper can drop in with zero changes elsewhere.

Key guarantees
--------------
* ``is_soft_signal`` is **always** True — this signal never claims to be
  a verdict.
* ``doc_score`` ∈ [0.0, 1.0].
* ``section_scores`` has exactly one entry per ``Section`` in the input
  ``NormalizedDoc``.
"""

from __future__ import annotations

import math
import re
from collections import Counter

from contracts import NormalizedDoc, StatisticalSignal


class Statistical:
    """StatisticalScorer implementation (Phase-1 heuristic stub).

    The real backend will be swapped behind ``_score_chunk`` without
    touching anything else in the codebase.
    """

    # ── public API (matches StatisticalScorer protocol) ─────────────
    def score_text(self, doc: NormalizedDoc) -> StatisticalSignal:
        """Return a calibrated soft signal for *doc*."""
        section_scores: list[dict] = []
        for sec in doc.sections:
            raw = self._score_chunk(sec.text)
            section_scores.append({"id": sec.id, "score": raw})

        doc_score = self._score_chunk(doc.text)

        return StatisticalSignal(
            doc_score=doc_score,
            section_scores=section_scores,
            is_soft_signal=True,
        )

    # ── private helpers (swappable backend) ─────────────────────────
    def _score_chunk(self, text: str) -> float:
        """Zero-shot LLM likelihood scorer using gpt2. Returns 0.0–1.0.

        Calculates the normalized Negative Log-Likelihood (NLL) of the text.
        AI-generated text typically has lower NLL (higher probability).
        We scale the NLL so that lower NLL -> higher score (more model-like).
        """
        if not text or not text.strip():
            return 0.0

        # Lazy load model to avoid heavy startup if unused
        if not hasattr(self, '_tokenizer'):
            import sys
            sys.modules['torchvision'] = None  # Bypass broken torchvision installation
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer
            import logging
            logging.getLogger("transformers").setLevel(logging.ERROR)
            
            # gpt2 is small and fast enough for CPU inference while providing a solid baseline
            model_id = "gpt2"
            self._tokenizer = AutoTokenizer.from_pretrained(model_id)
            self._model = AutoModelForCausalLM.from_pretrained(model_id)
            self._model.eval()
            self._device = "cuda" if torch.cuda.is_available() else "cpu"
            self._model.to(self._device)

        import torch
        
        # Tokenize and truncate to max length
        max_length = 512
        inputs = self._tokenizer(text, return_tensors="pt", truncation=True, max_length=max_length)
        input_ids = inputs["input_ids"].to(self._device)
        
        if input_ids.size(1) < 2:
            return 0.0  # Too short to score

        with torch.no_grad():
            # calculate loss (NLL)
            outputs = self._model(input_ids, labels=input_ids)
            nll = outputs.loss.item()
            
        # Calibration: NLL for GPT2 typically ranges from 2.0 (very AI) to 5.0+ (very human)
        # We invert and clamp this to a 0.0 - 1.0 range
        nll_ai_threshold = 2.0
        nll_human_threshold = 4.5
        
        # Invert: lower NLL = higher score (more model-like)
        score = (nll_human_threshold - nll) / (nll_human_threshold - nll_ai_threshold)
        return max(0.0, min(1.0, float(score)))

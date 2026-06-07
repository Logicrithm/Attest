---
name: manager-orchestration
role: MANAGER (you) — owns decisions, interfaces, integration, guardrails
---

# Manager Orchestration — read before assigning agents

You are the manager. Agents are employees. You make the judgment calls; they write code.

## What you own (never delegate)
- `contracts.py` — the frozen interfaces. Only you change it.
- The false-positive guardrails and the "never a verdict" rule (Spec Part 1 §7).
- Integration: assembling the modules and checking they fit.
- Sign-off: no agent's work merges until its test passes AND you approve.

## Build order (do NOT parallelize before the skeleton runs)
1. **Freeze `contracts.py`.** Hand it to every agent unchanged.
2. **Spine first (sequential):** Agent A (ingest) → Agent B (scoring + /analyze) using STUB signals. Get one document flowing end-to-end and returning a risk band.
3. **Then fan out (parallel):** Agents C (statistical), D (process-evidence), E (provenance) — each only touches its frozen interface, so they can run at the same time.
4. **Last:** Agent F (dashboard) once /analyze is stable.

## Rule for every agent
Each agent gets: its SKILL.md + `contracts.py` + the test it must pass. No test pass = no merge. If an agent wants to change a contract, it stops and asks you.

## Agent roster
- Agent A — Ingest & Normalize (spine)
- Agent B — Scoring & API (spine)
- Agent C — Statistical Signal (leaf, parallel)
- Agent D — Process-Evidence Engine (leaf, parallel — the moat)
- Agent E — Provenance Check (leaf, parallel)
- Agent F — Dashboard & Review UI (last)

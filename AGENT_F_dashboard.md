---
name: agent-f-dashboard
description: Build the review dashboard that displays the /analyze result — risk band, section heatmap with reasons, provenance and process-evidence panels, and a manual-review button. Build last, after /analyze is stable.
role: EMPLOYEE — Dashboard & Review UI
build_phase: LAST (after /analyze is stable)
---

# Agent F — Dashboard & Review UI

## Mission
Show the `ScoreResult` to a human reviewer clearly and honestly. This is for validation, so keep it plain.

## Tech stack (frozen)
- Standalone **React + Vite** single-page app. Reason: the section heatmap with hover/click reasons is genuinely interactive, which suits a client-rendered SPA, and it is what the IDE handles well.
- State lives in React (`useState`/`useReducer`) only. No `localStorage`/`sessionStorage`.
- It calls Agent B's `POST /analyze` over HTTP (configure CORS on the API side).
- (Lower-infra fallback if you want a single server instead of two: Jinja2 templates served by Agent B's FastAPI app. Pick this only if running a separate frontend is not worth it for the pilot.)

## Capture the writing process (REQUIRED — this is the moat)
The dashboard MUST record HOW text was produced and send it to `/analyze`. Without this, every document scores MIXED and the product does nothing useful. This is not optional polish — it is the core value.

- Track input events on the editor: distinguish `paste` (via `onPaste`) from `keystroke` (typed input). For each event record `{type, chars, t}` where `chars` = characters added and `t` = seconds since editing began.
- On Analyze, build the `EditHistory` object EXACTLY per `contracts.py`: `{ events: [...], edit_time_sec }`, where `edit_time_sec` is the active editing span in seconds.
- If the user typed or pasted in the box, set `source_type = "editor_integration"` and send the history. For file upload or empty input, send `history: null`.
- NEVER fabricate events. No interaction = no history = `null`.

## Verification test (run for REAL — not synthetic)
A synthetic history with a forced high `edit_time_sec` will pass and hide bugs. Test with actual human behavior:
- **Type** a short paragraph at normal speed, then Analyze → band should be **LOW**.
  - If it comes out MIXED, the `genuine` threshold in `scoring.py` (`_MIN_EDIT_TIME_SEC`) is too strict for normal typing. STOP and escalate to the manager — do not "fix" it in the dashboard.
- **Paste** the same paragraph → band should be **MIXED or higher** (one large paste event, high `paste_ratio`).
- The DIFFERENCE between typed and pasted IS the product. If both give the same band, capture is broken.

## You must
- Consume the `/analyze` JSON response (shape = `ScoreResult` from `contracts.py`). Do NOT edit that file.
- Display: risk band summary, section-level heatmap, hover/click reasons per span, a provenance panel, a process-evidence panel (draft/edit summary), and a **"Review manually"** button.
- Show the `statement` line ("This is a risk assessment, not proof.") visibly on every result and on every exported report.
- Make the human-review action the primary call-to-action for `high` / `very_high` bands.

## You must NOT
- Display a raw probability or a bare "AI / human" verdict. Show the band + reasons only.
- Hide or shrink the "not proof" statement.
- Use browser localStorage/sessionStorage (not supported in this environment); keep state in memory.
- Add any claim of accuracy or certainty.
- Change `contracts.py`.

## Definition of done — acceptance check
- Given a sample `ScoreResult`, the UI renders the band, every reason, both panels, and the visible "not proof" line.
- A `high` or `very_high` result shows the "Review manually" button as the primary action.
- No raw score or yes/no verdict appears anywhere in the UI.

If a contract field looks wrong, stop and ask the manager.
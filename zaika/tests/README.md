# Tests

Two layers:

## 1. Backend pytest suite — `tests/backend/` (Person A)

```bash
# from the repo root, after scripts/setup.sh (or using any venv with backend/requirements.txt)
backend/.venv/bin/python -m pytest tests/backend -q
```

**65 tests pass.** `conftest.py` isolates everything: temporary SQLite database, `NLU_FORCE_STUB=1`, `ASR_PROVIDER=none`, `TTS_PROVIDER=none`, `FOOD_PROVIDER=mock` — no network, keys or running model needed.

| File | Coverage |
|---|---|
| `test_pricing.py` | Fee math: packaging, delivery threshold/free delivery, platform cap, GST, rounding, spoken bill reads every charge (English + localised) |
| `test_api.py` | Health report, catalogue/search, cart CRUD with live bill, touch cart visible to voice, place/track/get order, order listing + errors, WebSocket turn roundtrip |
| `test_dialogue_rules.py` | Guardrails: explicit yes required, payment required before placing, address confirmed before placing, empty cart never orders, one question at a time, full price spoken, cheaper-option correction, over-budget extra yes, budget too low, language switch (voice + text), unclear request, low model confidence clarification, silent ASR → text input, repeat last order, cancel, unknown dish, localised greetings (en/hi/kn) |
| `test_nlu_fallback.py` | Model `/predict` used when reachable; model down / error status → rule-based stub fallback; `NLU_FORCE_STUB` never calls the model; stub output matches the intent/slot contract for sample utterances |
| `test_conversations.py` | Runs every fixture in `../conversations/*.json` turn-by-turn and asserts intent, stage, language, ask, order placement, cart state, reply fragments and UI events |

Note: `tests/backend/` sits at the repo root (shared `tests/` folder) rather than inside `backend/`; `conftest.py` adds `backend/` to `sys.path`.

## 2. Conversation fixtures — `tests/conversations/` (both people)

18 scripted dialogues in JSON covering English, Hindi, Kannada, Hinglish code-mixed, budget changes, corrections, language switch, unclear input, empty ASR, cancellation, repeat-last-order, payment changes and vegetable filtering. See [`conversations/README.md`](conversations/README.md).

## Manual / live checks

- Frontend: `cd frontend && npm run build` (TypeScript strict + Vite production build).
- Smoke: run `scripts/run_all.sh`, open http://localhost:5173, and run the flows in `docs/demo-script.md`.
- Fallback check: `SKIP_MODEL=1 scripts/run_all.sh` → turns show `nlu_source: "stub_fallback"` and the voice panel shows a "RULE-BASED FALLBACK · MODEL OFFLINE" tag under assistant bubbles.
- Person B's model tests live under `ml/tests/` and are run separately from `ml/`.

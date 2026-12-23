# ML Service (NLU)

FastAPI service that turns a user utterance into structured intent + slots + confidence + language using the Gemini API (with a lightweight rule-based fallback when Gemini is unavailable or not configured).

## Structure

- `serving/` — FastAPI app, request/response schemas, configuration and NLU engine
- `tests/` — schema, engine and API tests
- `evaluation/evaluate_live.py` — live multilingual Gemini evaluation
- `requirements.txt` — service dependencies

## Contract

Must match [`docs/intent-schema.md`](../docs/intent-schema.md) and [`docs/api-contract.md`](../docs/api-contract.md).

## Configuration

Copy `.env.example` to `.env` (or export the variables) and set `GEMINI_API_KEY` and `GEMINI_MODEL`.

`GET /health` reports service status, including whether Gemini is configured. `POST /predict` uses Gemini when configured and falls back to lightweight rules when credentials, the API or a valid structured response are unavailable.

## Run

From this directory, on port 8001:

```bash
../backend/.venv/bin/python -m uvicorn serving.main:app --host 0.0.0.0 --port 8001
```

## Test

```bash
../backend/.venv/bin/python -m pytest -q
```

Run the live evaluation from this directory:

```bash
../backend/.venv/bin/python evaluation/evaluate_live.py
```

Live evaluation excludes rule-fallback responses from its Gemini score; mocked unit tests are not model-accuracy measurements.

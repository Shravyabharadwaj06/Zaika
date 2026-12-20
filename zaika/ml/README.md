# ML serving (Person B)

The MVP uses Gemini API prompt engineering and structured JSON output for multilingual
NLU: text + language + state -> intent + slots + confidence.

## Structure
- `serving/` FastAPI app, request/response schemas, configuration, and Gemini engine
- `tests/` schema, engine, and API tests
- `evaluation/evaluate_live.py` live multilingual Gemini evaluation
- `requirements.txt` lightweight MVP dependencies
- `requirements-training.txt` preserved dependencies for possible future training

## Contract
Must match `docs/intent-schema.md` and `docs/api-contract.md` exactly.

## Configuration
Copy `.env.example` to `.env` and set `GEMINI_API_KEY` and `GEMINI_MODEL`.

The `/health` endpoint reports service status. `/predict` uses Gemini when
configured and logs when it falls back to lightweight rules because credentials,
the API, or a valid structured response are unavailable.

Run the API from this directory on port 8001 with:

```powershell
.\.venv\Scripts\python.exe -m uvicorn serving.main:app --host 0.0.0.0 --port 8001
```

Run unit tests with `.\.venv\Scripts\python.exe -m pytest -q`. Run the live
evaluation with `.\.venv\Scripts\python.exe evaluation\evaluate_live.py` from
this directory. Live evaluation excludes rule-fallback responses from its
Gemini score; mocked unit tests are not model-accuracy measurements.

# Setup

Zaika runs out of the box **without any API keys**: the backend uses its rule-based NLU fallback, mock food data and browser speech, and the frontend works fully by typing or clicking. Keys add Person B's Gemini model, Sarvam/Bhashini speech, and (optionally) Swiggy MCP.

## Prerequisites

- Python **3.11+** (3.12 tested) with `venv`
- Node.js **20+** and npm (Node 26 / npm 11 tested)
- Optional: Docker + Docker Compose v2 for the containerized demo
- Optional: a Chromium-based browser with microphone permission (or just type in the voice panel)

## 1. One-command local setup

```bash
scripts/setup.sh
```

This does:

1. Copies `.env.example` → `.env` if missing.
2. Creates `backend/.venv` and installs `backend/requirements.txt`.
3. Installs `ml/requirements.txt` into the same venv (used only to run Person B's `ml/serving` locally; `ml/` source is not modified).
4. Runs `npm install` in `frontend/`.

Then start everything:

```bash
scripts/run_all.sh
```

| Service | URL | Notes |
|---|---|---|
| Frontend | http://localhost:5173 | Vite dev server, proxies `/api` and `/ws` to the backend |
| Backend | http://127.0.0.1:8000 | `/docs` for Swagger, `/api/health` for status |
| Model service | http://127.0.0.1:8001 | Started only if `google-genai` is importable; otherwise skipped |

`run_all.sh` loads `.env`, starts the model service (unless `SKIP_MODEL=1`), the backend, and the frontend, and stops all of them on Ctrl-C. Ports can be changed with `MODEL_PORT` / `BACKEND_PORT` (the frontend proxy follows `BACKEND_PORT`).

> On macOS, `/bin/bash` 3.2 is sufficient for the scripts. On Windows use WSL or run the three commands manually below.

## 2. Manual local setup (three terminals)

```bash
# 0) env + deps
cp .env.example .env
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt -r ml/requirements.txt
(cd frontend && npm install)

# 1) model service — optional (Person B's ml/serving)
cd ml && ../backend/.venv/bin/python -m uvicorn serving.main:app --host 0.0.0.0 --port 8001

# 2) backend
cd backend && .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# 3) frontend
cd frontend && npm run dev
```

Environment variables are read from the process environment (the backend does not load `.env` itself). Either export them before starting (`set -a; . ./.env; set +a`) or pass them inline, e.g. `NLU_FORCE_STUB=true .venv/bin/python -m uvicorn …`.

### Running without the model (fastest, fully offline)

```bash
cd backend && NLU_FORCE_STUB=true .venv/bin/python -m uvicorn app.main:app --port 8000
```

Turns report `nlu_source: "stub"`. If you simply don't start the model and leave `NLU_FORCE_STUB=false`, turns report `nlu_source: "stub_fallback"` after a quick connection error — same behaviour, different label.

### Running with Person B's Gemini model

1. Put `GEMINI_API_KEY=…` and `GEMINI_MODEL=…` into `.env` (or export them).
2. Start `ml/` on port 8001 (command above, or `scripts/run_all.sh`).
3. Keep `NLU_URL=http://localhost:8001` (default) and `NLU_FORCE_STUB=false`.
4. Check `curl http://127.0.0.1:8001/health` → `{"status":"ok","model_version":…,"gemini_configured":true}`.
5. `curl http://127.0.0.1:8000/api/health` → `nlu.reachable: true`.

Without a valid key, `ml/serving` still starts and answers `/predict` with its own lightweight rules, so the backend receives `nlu_source: "model"` with rule-quality output. To force the backend's own stub regardless, set `NLU_FORCE_STUB=true`.

## 3. Docker Compose

```bash
cp .env.example .env     # optional; compose works with defaults
docker compose up --build
```

| Container | Port | Notes |
|---|---|---|
| `frontend` | 5173 | Vite dev server (`VITE_DEV_BACKEND=http://backend:8000`) |
| `backend` | 8000 | `DATA_DIR=/app/data/mock` (read-only mount of `./data/mock`), SQLite in named volume `zaika-data` at `/data/zaika.db`, `NLU_URL=http://model:8001` |
| `model` | 8001 | Image built from `./ml` (Person B's Dockerfile), env from `.env` |

Open http://localhost:5173. For a production-style frontend, run `npm run build` in `frontend/` and serve `dist/` from any static host with `VITE_API_BASE` pointing at the backend origin.

## 4. Configuration reference

All variables are documented in [`.env.example`](../.env.example). Summary:

| Variable | Default | Used by | Notes |
|---|---|---|---|
| `CORS_ORIGINS` | Vite dev origins | backend | `https://*.vercel.app` is always allowed |
| `DATABASE_URL` | `sqlite:///./zaika.db` | backend | Relative to the backend working directory |
| `DATA_DIR` | `<repo>/data/mock` | backend | Leave unset for default; do not set to empty |
| `DEMO_USER_ID` | `user-demo-1` | backend | Divya in `data/mock/users.json` |
| `DEFAULT_LANGUAGE` | `en` | backend | Session language when none is sent |
| `FOOD_PROVIDER` | `mock` | backend | `mock` or `swiggy_mcp` |
| `SWIGGY_MCP_URL`, `SWIGGY_MCP_TOKEN` | empty | backend | Only for `swiggy_mcp`; failure falls back to mock |
| `NLU_URL` | `http://localhost:8001` | backend | Person B's service |
| `NLU_TIMEOUT_SECONDS` | `6` | backend | Per-request timeout before stub fallback |
| `NLU_MIN_CONFIDENCE` | `0.55` | backend | Below → clarifying question |
| `NLU_FORCE_STUB` | `false` | backend | `true` skips the model entirely |
| `ASR_PROVIDER`, `TTS_PROVIDER` | `auto` | backend | `auto \| sarvam \| bhashini \| none`; `auto` needs the key |
| `SARVAM_API_KEY`, `SARVAM_BASE_URL` | empty / `https://api.sarvam.ai` | backend | Server-side speech |
| `BHASHINI_API_KEY`, `BHASHINI_BASE_URL` | empty / `https://dhruva-api.bhashini.gov.in` | backend | Server-side speech |
| `TRACKING_STAGE_SECONDS` | `30` | backend | Demo tracking speed |
| `VITE_API_BASE`, `VITE_WS_URL` | empty | frontend (build) | Set for split deployments; empty = same origin |
| `VITE_DEV_BACKEND` | `http://127.0.0.1:8000` | Vite dev proxy | Compose sets `http://backend:8000` |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | empty | `ml/serving` | Person B's model configuration |

When ASR/TTS providers are unset, `/api/health` reports `asr.provider: "none"` and `tts.provider: "browser"`. Speech output then uses the browser's `speechSynthesis` (`en-IN`, `hi-IN`, `kn-IN` voices when installed).

## 5. Seed / mock data

`data/mock/*.json` is committed; no seeding step is required. To regenerate it deterministically:

```bash
scripts/seed_data.sh              # rewrite data/mock files
scripts/seed_data.sh --reset-db   # also delete backend/zaika.db (orders)
```

## 6. Tests

```bash
# from repo root
backend/.venv/bin/python -m pytest tests/backend -q     # 65 passed

# frontend typecheck + production build
cd frontend && npm run build
```

The backend tests set their own temporary SQLite DB, `NLU_FORCE_STUB=1`, and no speech providers (see `tests/backend/conftest.py`), so they never touch your `.env` or the network. Person B's tests live in `ml/tests/` and are run with the same venv from `ml/`:

```bash
cd ml && ../backend/.venv/bin/python -m pytest -q
```

## 7. Deployment

The repository ships deploy-ready configuration; the accounts themselves are connected by whoever owns them.

| Piece | Host | Config file | Settings |
|---|---|---|---|
| `backend/` | Render Web Service | `render.yaml` (`zaika-backend`) | root dir `backend`, build `pip install -r requirements.txt`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health check `/api/health`. Set `CORS_ORIGINS` to your frontend origin and `NLU_URL` to the model service public URL (e.g. `https://zaika-model.onrender.com`). Optional: `SARVAM_API_KEY` / `BHASHINI_API_KEY`, `DATABASE_URL` (SQLite is ephemeral on free Render instances). |
| `ml/` | Render Web Service | `render.yaml` (`zaika-model`) | root dir `ml`, build `pip install -r requirements.txt`, start `uvicorn serving.main:app --host 0.0.0.0 --port $PORT`, health check `/health`. Set `GEMINI_API_KEY` and `GEMINI_MODEL`. |
| `frontend/` | Vercel | `frontend/vercel.json` | Root directory `frontend`; build `npm run build`, output `dist`. Set `VITE_API_BASE=https://<zaika-backend>.onrender.com` (the WS URL is derived, or set `VITE_WS_URL=wss://<zaika-backend>.onrender.com/ws`). `vercel.json` rewrites SPA routes such as `/cart` and `/tracking/ZK-…` to `index.html`. |

Steps:

1. **Render → New → Blueprint**, select this repository, apply `render.yaml`, fill the `sync: false` variables (`CORS_ORIGINS`, `NLU_URL`, `GEMINI_API_KEY`, `GEMINI_MODEL`).
2. Copy the `zaika-model` public URL into `NLU_URL` on `zaika-backend` and redeploy if needed. Check `https://<backend>/api/health` → `nlu.reachable: true` and `food_provider.provider: "mock"`.
3. **Vercel → Add New Project**, import this repository, set Root Directory to `frontend`, add `VITE_API_BASE`, deploy.
4. Set `CORS_ORIGINS` on `zaika-backend` to the Vercel production URL (Vercel preview `*.vercel.app` origins are always allowed by the backend) and redeploy.
5. Open the Vercel URL on a phone: the voice panel is fixed to the bottom of every page and typed input works there too.

Other hosts work identically: any Python host can run the two `uvicorn` commands, and any static host can serve `frontend/dist` built with `VITE_API_BASE` (configure an SPA fallback to `index.html` if the host doesn't read `vercel.json`).

**Sessions are in memory** — run a single backend worker (or add sticky sessions) for the demo.

## 8. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Voice panel says "REST fallback" | WebSocket not open yet or proxy missing `/ws` | Wait for reconnect; check the dev proxy target (`VITE_DEV_BACKEND`) or backend logs |
| Turns show `nlu_source: "stub_fallback"` | Model service not running on `NLU_URL` | Start `ml/` on `:8001` or set `NLU_FORCE_STUB=true` to make it intentional (`stub`) |
| Mic says "Microphone is not available / permission blocked" | Non-secure context or denied permission | Use `http://localhost:5173`, allow mic, or type in the panel |
| Assistant replies but no sound | Browser has no voice for `hi-IN`/`kn-IN` or autoplay blocked | Click/tap once on the page first; install system voices; replies are always shown as text |
| `Address already in use` on 8000/5173/8001 | Stale dev server | Stop the old process (`lsof -nP -iTCP:8000 -sTCP:LISTEN`) or use `BACKEND_PORT` / `MODEL_PORT` |
| Frontend boots to "Zaika cannot reach its kitchen backend" | Backend not running or proxy target wrong | Start the backend, check `http://127.0.0.1:8000/api/health`, refresh |
| `data/mock` not found in Docker | `DATA_DIR` misconfigured | Compose sets `DATA_DIR=/app/data/mock` and mounts `./data/mock` there |
| Order placed by voice but tracking shows old order | Using a different session after reload | "where is my order?" answers the session's `last_order_id`; reload restores it from localStorage |

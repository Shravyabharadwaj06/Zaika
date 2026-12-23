<div align="center">

# Zaika

**Don't navigate. Just speak. We'll take care of the rest.**

A multilingual, voice-first food ordering assistant for English, Hindi, Kannada and Hinglish — built with React, FastAPI and a Gemini-backed NLU service.

[![CI](https://github.com/Shravyabharadwaj06/Zaika/actions/workflows/ci.yml/badge.svg)](https://github.com/Shravyabharadwaj06/Zaika/actions/workflows/ci.yml)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-zaika--frontend--six.vercel.app-ff5200?style=flat-square&logo=vercel&logoColor=white)](https://zaika-frontend-six.vercel.app)
[![Backend](https://img.shields.io/badge/Backend-API%20Health-46E3B7?style=flat-square&logo=render&logoColor=white)](https://zaika-backend-8i8y.onrender.com/api/health)
[![Model](https://img.shields.io/badge/NLU%20Service-Health-46E3B7?style=flat-square&logo=render&logoColor=white)](https://zaika-model.onrender.com/health)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?style=flat-square&logo=react&logoColor=black)
[![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)](LICENSE)

### [Open the live app →](https://zaika-frontend-six.vercel.app)

</div>

---

## Overview

Zaika lets users discover, compare, order and track food by simply talking — in English, Hindi, Kannada or code-mixed Hinglish — while every step stays visible and tappable on screen.

It is designed for college students in rural and semi-urban India: regional-language users, budget-conscious diners and first-generation digital users. The same interface works for anyone who prefers speaking over typing.

**Live deployment**

| Service | URL | Notes |
|---|---|---|
| Frontend (Vercel) | **https://zaika-frontend-six.vercel.app** | React + Vite + Tailwind app, `VITE_API_BASE=https://zaika-backend-8i8y.onrender.com` |
| Backend (Render) | https://zaika-backend-8i8y.onrender.com/api/health | FastAPI API, mock catalogue (24 restaurants / 181 items across 4 cities), SQLite orders and profiles |
| NLU model (Render) | https://zaika-model.onrender.com/health | Gemini-backed `/predict` service with a rule-based fallback |

> Render free instances spin down when idle, so the first request after a pause can take ~30–60 seconds. The live backend currently runs with `NLU_FORCE_STUB=1` because no Gemini key is configured on the model service, so voice turns use the built-in rule-based NLU.

---

## Features

- **Voice-first ordering** — push-to-talk on Home with live transcript bubbles, quick-reply chips, spoken assistant replies and a "type instead" input. A floating mic stays available on every other page.
- **Multilingual** — English, Hindi and Kannada replies, Hinglish code-mixed input, and language switching mid-conversation by voice or with the `EN · हिं · ಕ` buttons.
- **Modern food ordering UI** — city-aware Home with search, cuisine categories, top restaurant chains and restaurant cards; plus Restaurant menu, Cart + bill, Checkout, Order Tracking, Offers and Profile pages.
- **Four serviceable cities** — Bengaluru, Mysuru, Mangaluru and Hubballi-Dharwad, with 24 restaurants, 181 menu items and locality-level pincode autofill.
- **Saved profile and addresses** — edit name, phone and preferred language; add, edit, delete and set default addresses across cities. Checkout only shows addresses in the delivery city and guides you to add one inline when needed.
- **Coupons and offers** — six offers (`WELCOME50`, `FEAST15`, `BIRYANI20`, `TIFFIN30`, `MYSURU40`, `COASTAL15`) validated server-side by restaurant, cuisine, city and minimum subtotal. The discount is a separate bill line and GST is calculated on the discounted subtotal.
- **Safe dialogue flow** — one question at a time; confirms quantity, payment, address and the full bill before an explicit "yes". Vague answers never place an order, and over-budget requests need an extra confirmation.
- **Hybrid voice + touch** — voice and taps share one session, cart, offer and order history. Touch checkout can place the same order, and the assistant can track it.
- **Graceful fallbacks** — rule-based NLU when the model is unavailable, mock food data when the optional Swiggy MCP provider is not configured, typed input when speech recognition returns nothing, and browser speech synthesis when TTS keys are absent.

---

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 18, TypeScript, Vite 5, Tailwind CSS, React Router, Web Speech API / MediaRecorder |
| Backend | Python, FastAPI, Pydantic, Uvicorn, SQLite, WebSockets |
| NLU service | FastAPI, Gemini API (`google-genai`), structured JSON output, rule-based fallback |
| Data | Deterministic JSON seed data for 4 cities, 24 restaurants, 181 menu items and 6 offers |
| Voice (optional) | Sarvam AI / Bhashini adapters for server-side ASR and TTS |
| Tooling | pytest, GitHub Actions CI, Docker Compose, Render Blueprint, Vercel |

---

## Architecture

```
Browser (React + Vite + Tailwind)
  │  mic audio / typed text                  ▲ assistant reply + audio
  │  WebSocket /ws  or  REST /api/voice/turn │ options, cart, bill, order events
  ▼                                          │
FastAPI backend (backend/app)
  ├─ voice/asr.py     audio → text (Sarvam / Bhashini, or browser fallback)
  ├─ nlu/client.py    POST /predict → NLU service (ml/serving, :8001)
  │                   └─ unreachable / slow / low confidence → rule-based stub
  ├─ dialogue/        state machine, slots, cart, guardrails, i18n replies
  ├─ providers/       FoodProvider: mock (default) | optional Swiggy MCP
  ├─ pricing.py       delivery, packaging, platform fee, offer discount, GST
  ├─ offers.py        offer catalogue + eligibility validation
  ├─ voice/tts.py     reply → speech (Sarvam / Bhashini, or browser voice)
  └─ store.py         SQLite orders, tracking timeline, profiles and addresses
```

- **Primary voice path:** WebSocket `/ws` for live turns and events, with `POST /api/voice/turn` as a REST fallback.
- **Dialogue stages:** `idle → options → quantity → payment → address → confirm → placed → tracking`.
- **Persistence:** sessions and carts live in memory; orders, tracking and profile/address edits are stored in SQLite.

Full details are in [`docs/architecture.md`](docs/architecture.md), [`docs/api-contract.md`](docs/api-contract.md) and [`docs/intent-schema.md`](docs/intent-schema.md).

---

## Project structure

```
Zaika/
├── backend/                 FastAPI app, dialogue manager, pricing, providers, voice adapters
│   └── app/
├── frontend/                React + Vite + Tailwind web app
│   ├── public/food/         Local food photos and credits
│   └── src/
├── ml/                      Gemini-backed NLU service, evaluation and tests
│   └── serving/
├── data/mock/               Deterministic seed data (restaurants, menus, locations, offers, users, fees)
├── docs/                    Architecture, API contract, intent schema and setup guide
├── scripts/                 setup.sh, run_all.sh, seed_data.sh, generate_mock_data.py, smoke_http.py
├── tests/                   Backend pytest suite (73 tests) and 18 conversation fixtures
├── .github/workflows/ci.yml GitHub Actions CI
├── docker-compose.yml       Local container stack (frontend, backend, model)
├── render.yaml              Render Blueprint for backend + NLU service
└── README.md
```

---

## Quick start

**Requirements:** Python 3.11+ and Node.js 20+ (macOS/Linux; on Windows use WSL or run the commands manually). No API keys are needed.

```bash
scripts/setup.sh      # creates .env, backend/.venv, and installs backend + model + frontend deps
scripts/run_all.sh    # starts model (:8001, optional), backend (:8000), frontend (:5173)
```

Open **http://localhost:5173**.

With no keys configured:

- Voice turns use the rule-based NLU stub (`nlu_source: "stub"` when `NLU_FORCE_STUB=true`, or `"stub_fallback"` when the model service is unreachable).
- Food data comes from `data/mock/` through the `mock` provider.
- Speech output uses the browser's `speechSynthesis`; you can also type into the voice panel. Add Sarvam or Bhashini keys to enable server-side ASR/TTS.

### Run manually

```bash
# 1) NLU model service (optional)
cd ml && ../backend/.venv/bin/python -m uvicorn serving.main:app --host 0.0.0.0 --port 8001

# 2) backend
cd backend && .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

# 3) frontend
cd frontend && npm run dev
```

### Docker Compose

```bash
cp .env.example .env        # optional; compose works with defaults
docker compose up --build
```

| Container | URL | Notes |
|---|---|---|
| `frontend` | http://localhost:5173 | Vite dev server, proxies `/api` and `/ws` to `backend:8000` |
| `backend` | http://localhost:8000 | `DATA_DIR=/app/data/mock`, SQLite in a named volume |
| `model` | http://localhost:8001 | NLU service built from `ml/`, configured from `.env` |

---

## Configuration

All variables and defaults are documented in [`.env.example`](.env.example). The main ones:

| Variable | Default | Purpose |
|---|---|---|
| `NLU_URL` | `http://localhost:8001` | NLU model service (`ml/serving`) |
| `NLU_FORCE_STUB` | `false` | Skip the model and use the rule-based stub |
| `FOOD_PROVIDER` | `mock` | `mock`, or `swiggy_mcp` with `SWIGGY_MCP_URL` / `SWIGGY_MCP_TOKEN` |
| `ASR_PROVIDER` / `TTS_PROVIDER` | `auto` | `auto \| sarvam \| bhashini \| none` |
| `SARVAM_API_KEY`, `BHASHINI_API_KEY` | empty | Server-side speech providers |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | empty | Gemini configuration for `ml/serving` |
| `DATABASE_URL` | `sqlite:///./zaika.db` | SQLite database for orders and profiles |
| `TRACKING_STAGE_SECONDS` | `30` | Demo tracking stage interval |
| `VITE_API_BASE`, `VITE_WS_URL` | empty | Remote backend URL for built/deployed frontend |
| `VITE_DEV_BACKEND` | `http://127.0.0.1:8000` | Vite dev proxy target |

---

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Provider, NLU, ASR/TTS status and fallback policy |
| `POST` | `/api/session` | Start a voice session (greeting, user, addresses, location, cart) |
| `POST` | `/api/voice/turn` | Process one text or audio turn |
| `WS` | `/ws` | Live voice channel (turns, events, language switching) |
| `GET` | `/api/restaurants`, `/api/categories`, `/api/search/items` | City-aware catalogue and search |
| `GET`/`POST`/`PATCH`/`DELETE` | `/api/cart/{session_id}/...` | Cart items, quantities and applied offer |
| `POST` | `/api/orders` | Place an order (payment and city address required) |
| `GET` | `/api/orders/{order_id}/track` | Live order tracking timeline |
| `GET` | `/api/offers` | Eligible offers for the active city and cart |
| `GET`/`PATCH`/`POST`/`DELETE` | `/api/users/{user_id}` and `/addresses` | Profile and saved address management |

Swagger UI is available at `http://localhost:8000/docs` locally. The full contract is in [`docs/api-contract.md`](docs/api-contract.md).

---

## Testing

```bash
# Backend tests (temp SQLite DB, forced NLU stub, no network)
backend/.venv/bin/python -m pytest tests/backend -q       # 73 passed

# NLU service tests
cd ml && ../backend/.venv/bin/python -m pytest -q         # 43 passed

# Frontend typecheck + production build
cd frontend && npm run build

# HTTP smoke test against a running local stack
FRONTEND_URL=http://127.0.0.1:5173 backend/.venv/bin/python scripts/smoke_http.py
```

CI runs all of the above on every push and pull request, including a boot smoke test that starts the backend and frontend and places a full order over HTTP.

---

## Deployment

Deployment configuration is committed and ready:

| Piece | Host | Config | Environment |
|---|---|---|---|
| `backend/` | Render Web Service | `render.yaml` (`zaika-backend`, root `backend`, health `/api/health`) | `CORS_ORIGINS` = frontend URL, `NLU_URL` = model service URL, optional `SARVAM_API_KEY` / `BHASHINI_API_KEY` |
| `ml/` | Render Web Service | `render.yaml` (`zaika-model`, root `ml`, health `/health`) | `GEMINI_API_KEY`, `GEMINI_MODEL` |
| `frontend/` | Vercel | Root `frontend`; `frontend/vercel.json` rewrites SPA routes | `VITE_API_BASE` = backend URL |

1. On Render, choose **New → Blueprint** and select this repository. Approve the two services and fill the `sync: false` variables.
2. Copy the `zaika-model` public URL into `NLU_URL` on `zaika-backend`.
3. Import the repository in Vercel with Root Directory set to `frontend` and add `VITE_API_BASE`.
4. Set `CORS_ORIGINS` on `zaika-backend` to the Vercel production URL and redeploy.

Free Render SQLite storage is ephemeral; attach a persistent disk or set an external `DATABASE_URL` for production use.

---

## Demo flow

1. **English voice order:** "show me dosa" → "first" → "2" → "cash on delivery" → confirm address → hear the full bill → "yes". Then ask "where is my order?".
2. **Budget guardrails:** "idli under 100" → "no, the cheaper one" → "3" → "upi" → "yes" → over-budget warning → "yes" again.
3. **Multilingual:** tap `हिं` or `ಕ`, or say "Hindi"/"Kannada"; switch languages mid-conversation.
4. **Hybrid touch path:** option card → Add → restaurant cart bar → cart bill → apply `WELCOME50` → checkout → tracking.
5. **Multi-city and offers:** explore Mysuru/Mangaluru, switch saved addresses, add an address inline at checkout, and apply a city or cuisine offer such as `COASTAL15`.
6. **Fallbacks:** run `SKIP_MODEL=1 scripts/run_all.sh`, try a vague answer or an over-budget request, or stay silent on the mic to see the text-input prompt.

### Rules the assistant enforces

- One question at a time; confirms quantity, total and address before ordering.
- Reads the full bill (food, discount, packaging, delivery, platform fee, GST, total) before the final yes.
- Never places an order without an explicit "yes"; confirming the address is not order confirmation; over-budget orders need an extra explicit yes.
- Payment must be explicitly chosen (UPI or Cash on Delivery); touch checkout also disables "Place order" until a payment method is selected.
- Corrections such as "no, the cheaper one" or "make it 3" are understood at any stage.
- Single-restaurant cart: adding from another restaurant clears the cart with a spoken note.

---

## Documentation

- [`docs/architecture.md`](docs/architecture.md) — components, flows, state machine and fallback matrix
- [`docs/api-contract.md`](docs/api-contract.md) — model service and backend REST/WS contract
- [`docs/intent-schema.md`](docs/intent-schema.md) — intents, slots and languages
- [`docs/setup.md`](docs/setup.md) — detailed setup, configuration, Docker and troubleshooting
- [`backend/README.md`](backend/README.md) · [`frontend/README.md`](frontend/README.md) · [`ml/README.md`](ml/README.md) · [`tests/README.md`](tests/README.md) · [`data/mock/README.md`](data/mock/README.md)
- Food photo credits: [`frontend/public/food/CREDITS.md`](frontend/public/food/CREDITS.md)

---

## Contributing

1. Fork the repository and create a focused branch (`feature/...` or `fix/...`).
2. Keep backend, frontend and model API changes in sync with `docs/api-contract.md`.
3. Run the backend tests, NLU tests and frontend build before opening a pull request.
4. Describe what changed, how it was tested, and any contract impact in the PR.

## Credits

- Food photography: Wikimedia Commons contributors — individual titles, authors and licenses are listed in [`frontend/public/food/CREDITS.md`](frontend/public/food/CREDITS.md).
- Built with React, Vite, Tailwind CSS, FastAPI and SQLite. Optional integrations: Google Gemini, Sarvam AI, Bhashini and the Swiggy MCP provider.

## License

Released under the [MIT License](LICENSE).

---

## Known limitations

- Server-side Sarvam/Bhashini ASR and TTS adapters are implemented but have only been exercised with the browser fallback because no provider keys are configured.
- The optional Swiggy MCP provider adapter has not been tested against a live Swiggy MCP server; the deployed demo uses the mock provider.
- The deployed NLU service answers with its rule-based fallback until `GEMINI_API_KEY` and `GEMINI_MODEL` are configured on Render. Set `NLU_FORCE_STUB=false` on the backend afterwards to enable it end to end.

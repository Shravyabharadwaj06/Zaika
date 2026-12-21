# Zaika

[![CI](https://github.com/Shravyabharadwaj06/Zaika/actions/workflows/ci.yml/badge.svg)](https://github.com/Shravyabharadwaj06/Zaika/actions/workflows/ci.yml)

> Don't navigate. Just speak. We'll take care of the rest.

Zaika is a multilingual, voice-first food ordering assistant built into a Swiggy-style web app. Users discover, compare, order and track food by simply talking — in English, Hindi, Kannada and code-mixed Hinglish — while every step stays visible and tappable on screen.

**Primary audience:** college students (rural / semi-urban, regional-language, budget-conscious, first-generation digital users).
**Expansion:** elderly users, homemakers, first-time internet users.

<p align="center">
  <img src="docs/screenshots/home-desktop.jpg" alt="Zaika home page: voice ordering strip, photo category circles, top restaurant chains and restaurant cards" width="100%" />
</p>

---

## Live deployment

Deployed from the CLI: backend + model on Render, frontend on Vercel.

| Piece | URL | Notes |
|---|---|---|
| Frontend (Vercel) | https://zaika-frontend-six.vercel.app | Swiggy-style UI, `VITE_API_BASE=https://zaika-backend-8i8y.onrender.com`, SPA rewrites from `frontend/vercel.json` |
| Backend (Render) | https://zaika-backend-8i8y.onrender.com/api/health | Root dir `backend`, mock catalogue (24 restaurants / 181 items across 4 cities), saved profiles/orders in ephemeral SQLite. `NLU_FORCE_STUB=1` because no Gemini key is configured |
| Model (Render) | https://zaika-model.onrender.com/health | Root dir `ml`; reachable, reports `gemini_configured: false` until `GEMINI_API_KEY` + `GEMINI_MODEL` are set |

Render free instances spin down when idle, so the first request after a pause can take ~30–60 s. Verified live: `BACKEND_URL=https://zaika-backend-8i8y.onrender.com python scripts/smoke_http.py` completes a full order, and the Vercel app loads the catalogue and returns order options from the voice panel.

---

## What is in this repo

Person A ("Swiggy Voice" playbook) shipped the complete product surface around Person B's NLU model:

- **Swiggy-style React app** — city-aware Home (search, categories, top chains, restaurant cards), Restaurant menu, Cart + bill, Checkout (UPI / Cash on Delivery), live Order Tracking, Offers page and Profile page.
- **Four serviceable cities** — Bengaluru (15 kitchens), Mysuru, Mangaluru and Hubballi-Dharwad (3 each), with 181 menu items. The header location picker switches between saved addresses or explores any city and locality; listings, categories and voice search follow the selected city.
- **Saved addresses and profile** — edit name, phone and preferred language; add, edit, delete and set default addresses across cities. Picking a known locality autofills its pincode. Checkout only shows addresses in the delivery city; exploring a city without a saved address guides you to add one inline before placing the order.
- **Offers and coupons** — six live offers (`WELCOME50`, `FEAST15`, `BIRYANI20`, `TIFFIN30`, `MYSURU40`, `COASTAL15`) validated on the backend against restaurant, cuisine, city and minimum subtotal. Apply or remove a code in cart or checkout; the discount is a separate bill line, GST is calculated on the discounted subtotal, and it is carried into voice bill readouts and placed orders.
- **Voice panel** — full push-to-talk panel on Home with live transcript bubbles, language switch (`EN · हिं · ಕ`), quick-reply chips and a "type instead" input. On cart, checkout, offers, profile and tracking it collapses to a floating mic so it never covers the primary action.
- **Dialogue manager (one question at a time)** — search → pick option → confirm quantity → choose payment → confirm address → read the **full bill** (food, discount, packaging, delivery, platform fee, GST, total) → **explicit yes** → order placed. It never places an order on a vague answer; over-budget requests need an extra confirmation.
- **Hybrid voice + touch** — voice and taps share one session cart, offer and order history; touch checkout can place the same order, and the voice assistant can track it.
- **Graceful fallbacks everywhere** — rule-based NLU stub when Person B's model is down, mock food data when Swiggy MCP is not configured, text input when ASR returns nothing, browser speech synthesis when TTS keys are absent.
- **Tests** — 73 backend tests, including 18 scripted multilingual conversation fixtures.

---

## Screenshots

| Location picker: saved addresses and explore cities | Offers and coupons |
|---|---|
| ![Location dialog with saved Home, College and Mysuru Family Home addresses plus four city tabs](docs/screenshots/location-picker.jpg) | ![Offers page with live coupon cards for Mysuru](docs/screenshots/offers.jpg) |

| Cart with coupon applied | Checkout with city-scoped address, payment choice and full bill |
|---|---|
| ![Cart with WELCOME50 applied, discount line and updated total](docs/screenshots/cart-offer.jpg) | ![Checkout showing Bengaluru addresses, UPI and Cash on Delivery, offer discount and total](docs/screenshots/checkout.jpg) |

| Checkout for Mangaluru with inline address and COASTAL15 | Live order tracking |
|---|---|
| ![Mangaluru checkout with newly added Coastal Stay address, COASTAL15 discount and COD](docs/screenshots/checkout-mangaluru.jpg) | ![Order tracking page with confirmed timeline, items, address, payment and discounted bill](docs/screenshots/tracking.jpg) |

| Profile and saved addresses | Voice ordering and restaurant menu |
|---|---|
| ![Profile page with editable name, phone, language and saved addresses](docs/screenshots/profile.jpg) | ![Voice panel with dosa results and option cards](docs/screenshots/voice-ordering.jpg) |
| | ![Biryani Bhavan restaurant page with photo header and menu](docs/screenshots/restaurant-menu.jpg) |

<p>
  <img src="docs/screenshots/home-mobile.jpg" alt="Zaika home page on a mobile screen with location picker, voice panel and categories" width="300" />
</p>

---

## How it works

```
Browser (React + Vite + Tailwind)
  │  mic audio / typed text                 ▲ assistant reply text + audio
  │  WebSocket /ws  or  REST /api/voice/turn│ options, cart, bill, order events
  ▼                                         │
FastAPI backend (backend/app)
  ├─ voice/asr.py     audio → text (Sarvam / Bhashini, or empty → browser fallback)
  ├─ nlu/client.py    POST /predict → Person B's model service (ml/serving, :8001)
  │                   └─ unreachable / slow / low confidence → rule-based stub
  ├─ dialogue/        state machine: slots, stage, cart, guardrails, i18n replies
  ├─ providers/       food provider interface: mock (default) | swiggy_mcp (optional)
  ├─ pricing.py       delivery, packaging, platform fee, offer discount, GST, free-delivery rule
  ├─ offers.py        offer catalogue + restaurant/city/cuisine/subtotal validation
  ├─ voice/tts.py     reply → speech (Sarvam / Bhashini, or empty → browser voice)
  └─ store.py         SQLite orders, tracking timeline + saved profiles/addresses
```

See [`docs/architecture.md`](docs/architecture.md) for diagrams, state machine and the fallback matrix, and [`docs/api-contract.md`](docs/api-contract.md) for every endpoint and event.

---

## Repo layout

| Folder | Owner | What it contains |
|---|---|---|
| `frontend/` | Person A | React + Vite + Tailwind app, voice panel, REST/WS clients; Swiggy-style home with local CC food photos (`frontend/public/food/CREDITS.md`) |
| `backend/` | Person A | FastAPI app: session, voice turn, catalogue, cart, orders, WS, dialogue manager, providers, pricing |
| `ml/` | Person B | Gemini-backed NLU serving (`/predict`, `/health`), evaluation — not modified by Person A |
| `data/mock/` | Person A | Deterministic seed data: 24 restaurants / 181 menu items across 4 cities, 6 offers, serviceable areas + pincodes, demo user with 3 saved addresses, fee rules |
| `tests/backend/` | Person A | pytest suite (73 tests) including 18 conversation scenarios |
| `tests/conversations/` | Both | Shared conversation fixtures in JSON (one per scenario) |
| `docs/` | Both | Architecture, API contract, intent schema, setup, demo script, git workflow |
| `scripts/` | Person A | `setup.sh`, `run_all.sh`, `seed_data.sh`, `generate_mock_data.py`, `smoke_http.py` |
| `.github/workflows/ci.yml`, `render.yaml`, `frontend/vercel.json` | Person A | GitHub Actions CI, Render Blueprint (backend + model), Vercel SPA config |

---

## Quick start (local, no API keys needed)

Requirements: Python 3.11+ and Node 20+ (macOS/Linux; on Windows use WSL or run the commands manually).

```bash
scripts/setup.sh      # creates .env, backend/.venv, installs backend + ml + frontend deps
scripts/run_all.sh    # starts model (:8001, optional), backend (:8000), frontend (:5173)
```

Open **http://localhost:5173**. With no keys configured:

- NLU runs through the backend's rule-based stub
  - `nlu_source: "stub"` if you set `NLU_FORCE_STUB=true`
  - `nlu_source: "stub_fallback"` when `/predict` is unreachable — e.g. `SKIP_MODEL=1 scripts/run_all.sh`
- With `ml/` dependencies installed, `run_all.sh` starts Person B's `/predict` on `:8001`; without `GEMINI_API_KEY` it answers from its own rule-based fallback.
- Food data comes from `data/mock/` via the `mock` provider.
- Speech output uses the browser's `speechSynthesis`; the mic records audio and posts it to `/api/voice/turn`, and you can always type in the voice panel. Set Sarvam/Bhashini keys to enable server-side ASR/TTS.

### Manual run (three terminals)

```bash
# 1) model service (optional)
cd ml && ../backend/.venv/bin/python -m uvicorn serving.main:app --host 0.0.0.0 --port 8001

# 2) backend
cd backend && .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

# 3) frontend
cd frontend && npm run dev
```

Vite proxies `/api` and `/ws` to `VITE_DEV_BACKEND` (default `http://127.0.0.1:8000`).

### Docker

```bash
cp .env.example .env        # optional; compose also works without it
docker compose up --build
```

- `frontend` → http://localhost:5173 (Vite dev server, proxies to `backend:8000`)
- `backend` → http://localhost:8000 (`DATA_DIR=/app/data/mock`, SQLite in a named volume)
- `model` → http://localhost:8001 (Person B's `ml/` image, configured from `.env`)

### Deploy

Deployment configuration is committed and ready for a free-tier demo setup:

| Piece | Host | Config | Environment |
|---|---|---|---|
| `backend/` | Render Web Service | `render.yaml` (`zaika-backend`, root dir `backend`, health check `/api/health`) | `CORS_ORIGINS` = Vercel URL, `NLU_URL` = public URL of `zaika-model`, optionally `SARVAM_API_KEY` / `BHASHINI_API_KEY` |
| `ml/` | Render Web Service | `render.yaml` (`zaika-model`, root dir `ml`, health check `/health`) | `GEMINI_API_KEY`, `GEMINI_MODEL` |
| `frontend/` | Vercel | Root directory `frontend`; `frontend/vercel.json` rewrites SPA routes (`/cart`, `/tracking/...`) to `index.html` | `VITE_API_BASE` = `https://<zaika-backend>.onrender.com` |

Steps: push this repo, open Render → **New → Blueprint** and select it (approve the two services, then fill the `sync: false` variables), deploy the frontend on Vercel with the backend URL, and finally set `CORS_ORIGINS` on Render to the Vercel domain. `https://*.vercel.app` previews are already allowed. SQLite on a free Render instance is ephemeral — fine for a demo; attach a persistent disk or `DATABASE_URL` for anything longer-lived.

### Environment variables

All variables, defaults and explanations live in [`.env.example`](.env.example). The important ones:

| Variable | Default | Purpose |
|---|---|---|
| `NLU_URL` | `http://localhost:8001` | Person B's model service |
| `NLU_FORCE_STUB` | `false` | Skip the model and use the rule-based stub |
| `FOOD_PROVIDER` | `mock` | `swiggy_mcp` + `SWIGGY_MCP_URL`/`SWIGGY_MCP_TOKEN` to swap in Swiggy |
| `ASR_PROVIDER` / `TTS_PROVIDER` | `auto` | `auto \| sarvam \| bhashini \| none` |
| `SARVAM_API_KEY`, `BHASHINI_API_KEY` | empty | Enable server-side speech |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | empty | Person B's model service |
| `VITE_API_BASE`, `VITE_WS_URL` | empty | Point the built frontend at a remote backend |
| `VITE_DEV_BACKEND` | `http://127.0.0.1:8000` | Vite dev proxy target |

---

## Tests

```bash
# backend (run from repo root; creates its own temp DB, forces the NLU stub, no network)
backend/.venv/bin/python -m pytest tests/backend -q

# frontend typecheck + production build
cd frontend && npm run build
```

- **Backend: 73 passed** — pricing rules (including offer discounts), REST + WebSocket API, locations/profile/address CRUD, offer validation and order persistence, city-address checkout guard, dialogue guardrails, NLU fallback behaviour, and 18 conversation fixtures (`tests/conversations/*.json`).
- **Frontend build:** `tsc --noEmit && vite build` passes cleanly.
- **Boot smoke in CI (`smoke` job):** after tests and build pass, CI starts the real backend (uvicorn on `:8000`) and frontend (Vite dev server on `:5173`), then runs `python scripts/smoke_http.py` over real HTTP — health, catalogue, session start, the English happy-path conversation (search → option → quantity → COD → address → bill read-out → explicit yes → order `ZK-…` placed → cart emptied), tracking timeline, app shell and the `/api` proxy. Run it locally against `scripts/run_all.sh` with:
  ```bash
  FRONTEND_URL=http://127.0.0.1:5173 backend/.venv/bin/python scripts/smoke_http.py
  ```
  The workflow can also be triggered by hand from the Actions tab (`workflow_dispatch`).
- **Manual E2E:** driven through a real headless Chrome over the Vite dev server and WebSocket channel — full voice order in English, voice tracking, option-card → restaurant → cart → checkout → tracking touch flow, the "vague answer must not place the order" guard, plus multi-city exploring, saved-address switching, profile edit, address add/edit/default/delete, offer apply/remove, UPI and COD orders with live tracking, the city-address checkout guard with inline address creation, and mobile header layout checks.

See [`tests/README.md`](tests/README.md).

---

## Demo

Follow [`docs/demo-script.md`](docs/demo-script.md) for a 3–5 minute walkthrough:

1. English voice order: "show me dosa" → "first" → "2" → "cash on delivery" → address confirmation → hear the full bill → "yes".
2. Ask "where is my order?" to hear live tracking; watch the timeline advance (`TRACKING_STAGE_SECONDS`, default 30s).
3. Kannada/Hindi budget flow: budget, cheaper option, correction, language switch mid-conversation.
4. Hybrid touch path: option card → Add → restaurant cart bar → cart bill → apply WELCOME50 → checkout (payment required) → tracking.
5. Multi-city + profile + offers: open the location picker, explore Mysuru/Mangaluru, switch saved addresses, add/edit/default/delete an address from Profile, browse live offers, and see the checkout guard when ordering in a city without a saved address (add one inline and apply COASTAL15).
6. Fallback demos: stop the model service (`nlu_source=stub_fallback`), try a vague/over-budget request, and use "type instead" when audio is empty.

---

## Key rules the assistant enforces

- One question at a time; confirms **quantity**, **total** and **address** before ordering.
- Reads the **full bill** (food, packaging, delivery, platform fee, GST, total) before asking for the final yes.
- **NEVER places an order without an explicit "yes"**; "address confirmed" is not order confirmation; an over-budget request needs an extra explicit yes.
- Payment is always explicitly chosen (UPI or Cash on Delivery); touch checkout also disables "Place order" until a payment method is picked.
- Corrections ("no, the cheaper one") are understood at any stage.
- Language can be switched mid-conversation by voice ("Kannada", "Hindi", "English") or by tapping the `EN · हिं · ಕ` buttons.
- Single-restaurant cart: adding an item from another restaurant clears the cart with a spoken note.
- Low confidence → clarifying question; model down → rule-based stub; ASR empty → `needs_text_input=true` + text input focus; MCP down → mock provider.

---

## Team & ownership

- **Person A:** product, frontend, backend, voice I/O, integration, demo.
- **Person B:** data, model training/evaluation, `ml/serving`.
- `ml/` is owned by Person B and was not modified in Person A's feature branch; Person A consumes it only through `POST /predict` and `GET /health`.
- The frozen contracts in [`docs/intent-schema.md`](docs/intent-schema.md) and [`docs/api-contract.md`](docs/api-contract.md) are matched exactly.

## Docs

- [`docs/architecture.md`](docs/architecture.md) — components, flows, state machine, fallback matrix
- [`docs/api-contract.md`](docs/api-contract.md) — model service + backend REST/WS contract
- [`docs/intent-schema.md`](docs/intent-schema.md) — frozen intents, slots, languages
- [`docs/setup.md`](docs/setup.md) — detailed setup, configuration, Docker, troubleshooting
- [`docs/demo-script.md`](docs/demo-script.md) — demo walkthrough + fallback demos
- [`docs/git-workflow.md`](docs/git-workflow.md) — branching, PR and review rules

## Known limits / next steps

- Server-side ASR/TTS adapters are wired for Sarvam/Bhashini but were exercised only with the browser fallback (no provider keys available). Live keys + a quick smoke test are the next step.
- The `swiggy_mcp` provider is an adapter behind the same `FoodProvider` interface; it was not tested against a live Swiggy MCP server, so the demo uses `mock`.
- Person B's `/predict` was validated through its own tests and contract; end-to-end Gemini accuracy depends on `GEMINI_API_KEY` and `GEMINI_MODEL`.
- Live deployment uses `NLU_FORCE_STUB=1`: Person B's model service is deployed and reachable at `https://zaika-model.onrender.com`, but without `GEMINI_API_KEY` it runs its own `rule-based-fallback`, which misread bare quantity replies in live testing — add the Gemini key/model env vars and set `NLU_FORCE_STUB=false` on Render to enable it end-to-end.
- The backup demo video still needs to be recorded.

# Backend (Person A)

FastAPI server that runs the conversation: voice turns, dialogue state machine, city-aware food data, offers, profile/address persistence, cart, checkout, orders and live tracking over REST + WebSocket.

## Run

```bash
# from backend/ (after scripts/setup.sh)
.venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

- Swagger UI: http://localhost:8000/docs
- Health / capability report: `GET /api/health` (shows active food provider, NLU reachability, ASR/TTS mode and fallback policy)
- Config comes from environment variables — see [`../.env.example`](../.env.example). No `.env` loader is used inside the app; `scripts/run_all.sh` exports the file, and Docker passes variables in.

## Structure

```
app/
├── main.py              FastAPI app, CORS, routers, GET / and /api/health
├── config.py            Settings dataclass read from env vars (cached)
├── deps.py              Shared provider + dialogue manager instances
├── schemas.py           Pydantic models: Predict contract, catalogue, cart, bill, orders, TurnRequest/TurnResponse, UIEvent
├── pricing.py           Delivery (free ≥ ₹499), packaging ₹6/item, platform 3% capped ₹25, offer discount, GST 5% on discounted subtotal, rounding; bill lines
├── offers.py            Loads data/mock/offers.json, validates cart/restaurant/city/cuisine/min-subtotal, computes discount
├── i18n.py              Language detection/normalisation + reply templates for en, hi, kn (English fallback for ta/te/mixed)
├── store.py             SQLite persistence (stdlib sqlite3): orders + tracking timeline stages, and ProfileStore for profile/addresses over seed users.json
├── providers/
│   ├── base.py          FoodProvider interface + FoodProviderError
│   ├── mock_provider.py Mock provider over data/mock (24 restaurants / 181 items across 4 cities, 6 offers, locations with areas/pincodes), city filtering, search, profile/address CRUD, offer-aware order placement, stage timeline
│   ├── swiggy_mcp.py    Optional Swiggy MCP adapter (same interface)
│   └── factory.py       Picks provider from FOOD_PROVIDER; falls back to mock if MCP is unavailable/broken
├── nlu/
│   ├── rule_based.py    Multilingual fallback NLU (intents + slots), Indic-script safe matching
│   └── client.py        Calls Person B's POST /predict; timeout, confidence check, health(), stub fallback (source=stub|stub_fallback)
├── dialogue/
│   ├── session.py       In-memory Session + session_store (cart, offer_code, stage, query, options, payment/address, location city/area, history, last order)
│   └── manager.py       Dialogue state machine (search, refine, select, quantity, payment, address, bill confirm incl. discount, order, track, cancel, repeat)
├── voice/
│   ├── asr.py           ASR adapters (Sarvam / Bhashini) + status; no key/audio → empty transcript so UI asks for text
│   └── tts.py           TTS adapters (Sarvam / Bhashini) + status; fallback = browser speechSynthesis
├── services/
│   ├── voice_service.py   run_turn(): ASR → NLU → manager → TTS, builds TurnResponse
│   └── session_service.py build_cart(): cart lines + active-offer validation + discounted bill from provider prices & fees
└── routers/
    ├── session.py       POST /api/session, GET /api/session/{id}, PATCH /api/session/{id}/location
    ├── voice.py         POST /api/voice/turn
    ├── restaurants.py   /api/restaurants, /api/categories, /api/restaurants/{id}, .../menu, /api/search/items, /api/locations (all city-aware)
    ├── profile.py       /api/users/{user_id}, PATCH profile, POST/PATCH/DELETE addresses
    ├── offers.py        GET /api/offers with city/restaurant/session eligibility
    ├── cart.py          /api/cart/{session_id} (get, add, patch, delete, clear, POST/DELETE offer)
    ├── orders.py        /api/orders (place with city-address guard, list by session, get, track)
    └── ws.py            WS /ws live voice channel
```

## Turn pipeline

1. `voice_service.run_turn` runs ASR on `audio_base64` if present; otherwise uses `text`.
2. If no transcript is available → reply asks the user to repeat/type, `needs_text_input=true`, no state change.
3. `nlu_client` builds `{text, language_hint, state}` and calls `NLU_URL/predict`. On timeout/error/invalid response it calls the rule-based stub (`nlu_source="stub_fallback"`). `NLU_FORCE_STUB=1` uses the stub directly (`nlu_source="stub"`).
4. Low confidence (`< NLU_MIN_CONFIDENCE`) → clarifying question; the stage is preserved so the user can recover.
5. `DialogueManager` applies the intent and returns `reply`, next `stage`, `ask`, `options`, `cart`, `bill`, `order`, `events`.
6. `tts.synthesize` returns audio when a provider is configured; otherwise `audio_base64=null` and the browser speaks `reply`.

## Dialogue rules implemented

- One question at a time, tracked by `session.stage`: `options → quantity → payment → address → confirm → placed` (with `idle`, `tracking` and `browsing` states between flows).
- Reads the full bill before the final confirmation, including any applied offer discount; explicit "yes" required to place; vague replies re-ask; over-budget triggers an explicit extra confirmation.
- Offers apply to the single-restaurant session cart; invalid codes are rejected with a reason, and the offer auto-clears if the cart drops below its minimum or switches restaurant.
- Order placement requires a saved address in the selected city; exploring a city without one still shows its restaurants, and `POST /api/orders` returns a guiding `400` until an address is added there.
- Payment must be explicitly `upi` or `cod`; "yes" to address confirmation is not order confirmation.
- Accepts corrections ("no, the cheaper one", "change payment to UPI", quantity/option changes), `cancel`, `repeat_last_order`, `track_order` at any time.
- Language switch by explicit phrase ("speak Kannada", "हिंदी में बोलो") or tap; unknown/low-confidence text is clarified in the current language.
- Single-restaurant cart enforced identically in the dialogue manager and cart API.

## Tests

From the repo root:

```bash
backend/.venv/bin/python -m pytest tests/backend -q
```

73 tests live in [`../tests/backend`](../tests/backend) (shared location) with `conftest.py` forcing a temporary SQLite DB, `NLU_FORCE_STUB=1`, no ASR/TTS providers and the mock food provider. They cover pricing/offers, catalogue/location/profile/address APIs, order persistence and city-address guard, dialogue guardrails, NLU fallback and the 18 conversation fixtures.

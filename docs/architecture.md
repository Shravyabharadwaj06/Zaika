# Architecture

Zaika is a voice-first, multilingual food ordering app. This document describes the shipped components, the request flows (REST + WebSocket), the dialogue state machine, the guardrails, and every fallback path.

## 1. Components

```
┌─────────────────────────────────────────────────────────────────────────┐
│ Browser (frontend/, React 18 + Vite + Tailwind)                         │
│                                                                         │
│  Pages: Home · Restaurant · Cart · Checkout · Tracking · Offers · Profile│
│  VoicePanel: full panel on Home, floating mic on other pages           │
│  AppContext: session boot, cart state, WS client, REST fallback, speech │
│  lib: api.ts (REST) · speech.ts (speechSynthesis / server audio)        │
│       recorder.ts (MediaRecorder → base64) · config.ts (URLs)           │
└───────────────┬───────────────────────────────────▲─────────────────────┘
     REST /api │   WS /ws (turns + events)         │ replies, audio, state
                ▼                                   │
┌─────────────────────────────────────────────────────────────────────────┐
│ Backend (backend/app, FastAPI :8000)                                    │
│                                                                         │
│  routers: session · voice · restaurants · cart · orders · profile ·     │
│           offers · ws                                                   │
│  services/voice_service.run_turn: ASR → NLU → DialogueManager → TTS     │
│  dialogue/manager.py: stages, guardrails, i18n replies, UI events       │
│  dialogue/session.py: in-memory Session + session_store                 │
│  nlu/client.py: POST {NLU_URL}/predict → rule-based fallback stub       │
│  providers/: FoodProvider interface → mock | swiggy_mcp (+ fallback)    │
│  pricing.py: delivery, packaging, platform fee, offer discount, GST      │
│  offers.py: offer catalogue + eligibility validation                     │
│  store.py: SQLite orders, tracking timeline + saved profiles            │
│  voice/asr.py, voice/tts.py: Sarvam/Bhashini adapters or empty result   │
└───────┬─────────────────────┬──────────────────────┬────────────────────┘
        │ HTTP /predict       │ HTTP tools/call      │ sqlite3 file
        ▼                     ▼                      ▼
┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
│ ml/serving :8001 │  │ Swiggy MCP       │  │ zaika.db         │
│ (Person B,       │  │ (optional, needs │  │ orders table     │
│  Gemini NLU)     │  │  partner access) │  │ (DATABASE_URL)   │
└──────────────────┘  └──────────────────┘  └──────────────────┘
        ▲
        │ shared vocabulary / seed data
┌───────┴────────────────────────────────────────────────────────────────┐
│ data/mock/: restaurants.json (24) · menus.json (181) · locations.json · │
│             offers.json · users.json · fees.json                       │
└────────────────────────────────────────────────────────────────────────┘
```

- **Frontend** (`frontend/src`) — see [`../frontend/README.md`](../frontend/README.md).
- **Backend** (`backend/app`) — see [`../backend/README.md`](../backend/README.md).
- **Model service** (`ml/serving`, Person B) — FastAPI `/predict` + `/health`; contract frozen in [`intent-schema.md`](intent-schema.md).
- **Data layer** — `data/mock` is loaded by the mock provider; sessions/carts are in process memory; placed orders and their tracking timeline are persisted in SQLite by `store.py`. The Swiggy MCP provider, if enabled, owns orders on its side.

## 2. Flows

### 2.1 Text or voice turn over WebSocket (primary path)

1. App boots: `POST /api/session` → creates a session (`sess-…`), greeting, demo user + addresses, empty cart.
2. App opens `WS /ws?session_id=…&language=…`; server replies `{type:"session", session_id, language}`. The voice panel shows **Live voice channel**.
3. User types/speaks. For speech the browser records a short clip (`MediaRecorder`) and sends `{type:"turn", audio_base64, audio_mime, language}`; for typing `{type:"turn", text, language}`.
4. Server immediately sends `{type:"listening"}`, then runs the pipeline in a threadpool:
   - **ASR** — `voice/asr.py` transcribes base64 audio when a provider is configured. With no provider/empty audio the transcript is empty → reply asks to repeat, `needs_text_input=true`, event `input_mode`.
   - **NLU** — `nlu/client.py` sends `{text, language_hint, state:{current_dish, budget, cart, last_question}}` to `POST {NLU_URL}/predict`. Any timeout, HTTP error or invalid payload triggers the built-in rule-based NLU (`rule_based.py`).
   - **Dialogue** — `DialogueManager.handle` applies confidence gating and the stage machine, produces `reply`, `ask`, `options`, `cart`, `bill`, `order`, `events`.
   - **TTS** — `voice/tts.py` synthesises `reply` when Sarvam/Bhashini is keyed; otherwise `audio_base64=null` and the browser speaks the text via `speechSynthesis`.
5. Server sends `{type:"turn_result", ...TurnResponse}`. The frontend applies it exactly like a REST turn result: bubbles, events, cart, bill, speech.
6. `ping`/`pong` keepalive and `{type:"language", language}` messages are also handled on the same socket.

### 2.2 REST fallback

If the WebSocket is not open (proxy/CDN issue, reconnect window), `AppContext.sendTurn` uses `POST /api/voice/turn` with the same `TurnRequest` and applies the same `TurnResponse`. The panel header switches from "Live voice channel" to **REST fallback**. A 20 s WS turn timeout resets a stuck "thinking" state.

### 2.3 Touch + voice hybrid

- Touch actions (Add from an option card, ADD/steppers on the menu, cart steppers, Clear cart) call `/api/cart/{session_id}/...`, which mutates the **same session cart** the dialogue manager uses. The next voice turn sees the updated cart and bill.
- Voice option picks emit `select`/`navigate` events; the app client-side navigates to the restaurant page, highlights the item and scrolls to it.
- Touch checkout (`POST /api/orders`) and voice checkout share the single-restaurant cart and the strict payment requirement; placing from either clears the cart and navigates to `/tracking/{orderId}`.
- After placing, `AppContext` remembers `lastOrderId` (localStorage + session), so "where is my order?" works even after a page reload.

### 2.4 Multi-city location, profile, addresses and offers

- **Location state** — each session stores `address_id`, `city` and `area`. `PATCH /api/session/{session_id}/location` accepts either a saved `address_id` (selecting its city/area) or a browsable `{city, area}` pair validated against `data/mock/locations.json`.
- **City-aware catalogue** — `GET /api/restaurants`, `/api/categories` and `/api/search/items` accept `city`; the Home page refetches when the browsing city changes. Voice search for dishes respects the same session city.
- **Explore vs deliver** — exploring another city changes the visible restaurants without needing a saved address. Checkout filters saved addresses to the selected city and `POST /api/orders` returns `400` with `"Add a delivery address in {city} before placing this order."` if none exists. The checkout page offers an inline address form (`AddressForm`) which saves the address, selects it for the session and clears the guard.
- **Profile and addresses** — `ProfileStore` in `store.py` persists edits to name, phone, preferred language and saved addresses in SQLite `profiles`, layered over the seed `data/mock/users.json` so changes survive backend restarts and apply to new sessions. Address CRUD validates city, locality and 6-digit pincode; deleting the default promotes the next address.
- **Offers** — `offers.json` contains six offers with discount type/value, minimum subtotal, optional restaurant/cuisine/city restrictions and caps. `offers.validate_offer` checks the current cart before applying; the session stores a single `offer_code`. `build_cart` auto-clears the offer if the cart drops below the minimum or switches restaurant. Applying/removing returns the full cart and bill; the discount line sits before GST and is included in `/api/voice/turn` bill readouts. Placing an order snapshots the discounted bill and clears the offer.

### 2.5 Order tracking

`MockFoodProvider.track_order` derives the timeline from `placed_at` and `TRACKING_STAGE_SECONDS` (default 30):

```
confirmed (at placed_at) → preparing → out_for_delivery → delivered
```

`GET /api/orders/{id}/track` returns the order with `status` and the reached `tracking` entries. `TrackingPage` polls every 3 s until `delivered` and renders the timeline, items, address, payment and bill. Starting at order placement, the first stage (`confirmed`) is reached immediately; later stages unlock over time.

## 3. Dialogue state machine

`Session.stage` drives the conversation. `ask` in `TurnResponse` tells the UI which quick-reply chips to show.

```
             search_food / refine_search
   idle ─────────────────────────────────────▶ options ──select_option──▶ quantity
     ▲                                            │                         │  set_quantity
     │                                            │ no results              ▼
     │                                            ▼                      payment ◀── choose_payment / change
     │                                         idle (offer raise budget)     │
     │                                                                      ▼
     │                                                                   address ◀── change address
     │                                                                      │  confirm_address
     │                                                                      ▼
     │                                                                   confirm ◀── choose_payment change
     │                                                                      │ explicit "yes" (confirm_order)
     │                                                                      ▼
     │                                                                   placed ──▶ tracking (track_order)
     └──────────────────────── cancel / reset ────────────────────────────┘
```

| Stage | `ask` | Meaning / what the assistant expects next |
|---|---|---|
| `idle` | `null` / `search_food` | No pending flow. A dish/budget/cuisine request starts a search. |
| `options` | `select_option` | Options were read aloud and rendered as cards. Accepts "first/second/third", "the cheaper one", item name, refine ("only veg", cheaper budget), or a new search. |
| `quantity` | `quantity` | A dish is selected (`session.selected`), waiting for quantity ("1", "2 plates", "do kadak"). |
| `payment` | `payment` | Cart has items, waiting for explicit `UPI` or `cash on delivery`. |
| `address` | `confirm_address` | Waiting for address confirmation ("yes", "home address", "college"). |
| `confirm` | `confirm_order` | Full bill was read. Only an explicit yes places the order; "no" asks what to change and keeps the stage. |
| `placed` | `null` | Order placed; `last_order_id` saved. Offers tracking/repeat/new order. |
| `tracking` | `null` | Last turn reported tracking status. |

### Guardrails (enforced in `DialogueManager`, covered by tests)

- **Explicit yes only** — `confirm_order` places the order only when the NLU/stub marks explicit affirmation and `stage == "confirm"`. Vague replies ("hmm", "okay maybe", unrelated text) re-read the prompt; they never place an order.
- **Over budget** — when the computed total exceeds `session.query.budget`, ordering requires an additional explicit yes (`over_budget_ack`); until then the reply reads the over-budget warning and keeps `confirm`.
- **Payment is explicit** — UPI or COD must be chosen; an empty/unknown payment never advances to address. "yes" at the payment stage does not pick a default.
- **Address ≠ order** — confirming the address advances to `confirm` and triggers the full bill readout; it does not place the order.
- **Full bill readout** — `confirm` reply always reads food subtotal, packaging, delivery, platform fee, taxes (GST) and total before "Say yes".
- **One question at a time** — each reply ends with the single next question (`ask`).
- **Corrections** — "no, the cheaper one", "make it 3", "second", "change to UPI" are applied in place without losing the rest of the state.
- **Single-restaurant cart** — adding an item from another restaurant clears the old cart and adds a spoken note (`new_restaurant_note`), both in voice and in the cart API.
- **Language switch** — an explicit phrase ("Kannada", "Hindi", "English", "ಕನ್ನಡದಲ್ಲಿ ಮಾತಾಡು") or the `EN · हिं · ಕ` buttons switches replies, TTS language and greeting. Language hints from scripts/romanised words are detected in the NLU stub.
- **ASR empty** — returns `needs_text_input=true` + `input_mode` event, prompt repeats and focuses the text field; state is untouched.
- **Low confidence** — `< NLU_MIN_CONFIDENCE` → clarifying question that preserves the current stage.

### Language handling

- Supported reply templates: `en`, `hi`, `kn` (`backend/app/i18n.py`); `ta`, `te`, `mixed` are accepted in the contract and fall back to English templates, while the browser speaks with the matching `*-IN` voice when available.
- The rule-based NLU recognises dishes, quantities, ordinals, yes/no, payment modes, budgets, diet, cancellation, tracking and language-switch keywords in English, Hindi (Devanagari + romanised) and Kannada (Kannada script + romanised), plus Hinglish.

## 4. Fallback matrix

| Failure | Detection | Behaviour | Visible signal |
|---|---|---|---|
| NLU model down/timeout/error | `nlu/client.py` connection error, non-200, bad JSON, timeout (`NLU_TIMEOUT_SECONDS`) | Rule-based NLU stub answers; pipeline continues | `nlu_source="stub_fallback"`, bubble tag "RULE-BASED FALLBACK · MODEL OFFLINE", `/api/health.nlu.reachable=false` |
| `NLU_FORCE_STUB=true` | config | Rule-based stub directly, model never called | `nlu_source="stub"` |
| Low NLU confidence | `confidence < NLU_MIN_CONFIDENCE` | Clarifying question, stage preserved | event `low_confidence` |
| ASR provider absent or returns empty | empty transcript | Repeat prompt + text input focus, state unchanged | `needs_text_input=true`, event `input_mode` |
| TTS provider absent | no API key / `TTS_PROVIDER=none` | Browser `speechSynthesis` speaks `reply` | `/api/health.tts.provider="browser"` |
| Swiggy MCP unavailable / not configured | `FOOD_PROVIDER=swiggy_mcp` but URL missing or call fails | Factory falls back to mock provider | `/api/health.food_provider.provider="mock"` |
| WebSocket not open / drops | socket state | REST `/api/voice/turn` for turns | Header "REST fallback" |
| WS turn stuck > 20 s | frontend timer | Resets to idle + system message | transcript system bubble |
| Backend unreachable at boot | `/api/session` error | Error screen with start instructions + typed input still available once backend is up | error card |

## 5. Persistence & state

- **Sessions/carts**: in-process memory (`session_store`). Restarting the backend clears them; the frontend creates a new session on reload. That is intentional for a stateless demo deployment.
- **Orders**: SQLite via `DATABASE_URL` (`sqlite:///./zaika.db` relative to the backend working directory). Stores order id (`ZK-XXXXXX`), session, user, restaurant, lines, bill (including discount/offer fields), payment mode, address, `placed_at`, ETA, status/tracking JSON.
- **Profiles**: SQLite `profiles` table (`ProfileStore`) stores user name, phone, preferred language and saved addresses, overriding seed `users.json`; new sessions boot from the persisted default address.
- **Tracking**: derived deterministically from `placed_at` and `TRACKING_STAGE_SECONDS`, so polling after restarts stays consistent.
- **Frontend**: `lastOrderId` is kept in localStorage; messages live in React state (last 41 bubbles retained).

## 6. Swapping providers

Both food sources implement `FoodProvider` (`backend/app/providers/base.py`): city-aware catalogue (`list_restaurants`, `get_restaurant`, `get_menu`, `get_menu_with_restaurant`, `search_items`, `get_item`), profile/address CRUD (`get_user`, `update_user`, `add_address`, `update_address`, `delete_address`), location metadata (`list_locations`), ordering (`place_order`, offer-aware) and tracking (`track_order`), plus `health()`.

- `FOOD_PROVIDER=mock` (default) reads `data/mock/*.json`.
- `FOOD_PROVIDER=swiggy_mcp` with `SWIGGY_MCP_URL` / `SWIGGY_MCP_TOKEN` uses Streamable-HTTP JSON-RPC `tools/call` against Swiggy MCP. If construction fails, `providers/factory.py` logs a warning and returns the mock provider.

Speech providers are selected similarly in `voice/asr.py` and `voice/tts.py` via `ASR_PROVIDER` / `TTS_PROVIDER` (`auto` picks a provider only when its API key is present).

## 7. Pricing

`backend/app/pricing.py` is the single source of truth (fees from `data/mock/fees.json`):

- packaging = ₹6 × total items
- delivery = ₹0 when food subtotal ≥ ₹499, else ₹35
- platform fee = min(₹25, 3% × subtotal)
- offer discount = flat value or percentage (capped), shown as a separate negative bill line when valid
- GST = 5% × (discounted subtotal + packaging + delivery + platform fee)
- total = rounded to nearest rupee

The same `Bill` object feeds the cart page, checkout, tracking page, `/api/voice/turn` responses and the spoken bill.

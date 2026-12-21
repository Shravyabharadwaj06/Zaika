# API Contract

This file describes both halves of the system: Person B's model service (`ml/serving`) and Person A's backend (`backend/app`). Intent and slot names are frozen in [`intent-schema.md`](intent-schema.md); both sides must match exactly.

- Backend base URL (dev): `http://127.0.0.1:8000` — interactive docs at `/docs`
- Model base URL (dev): `http://127.0.0.1:8001`
- JSON everywhere, UTF-8, prices in INR.

---

## Model service (owned by Person B, `ml/serving`)

### POST /predict
Request fields: `text`, `language_hint`, `state` (current_dish, budget, cart, last_question)
Response fields: `intent`, `slots`, `confidence`, `language`

### GET /health
Returns service status and model version.

Backend usage (`backend/app/nlu/client.py`): posts to `{NLU_URL}/predict` with `NLU_TIMEOUT_SECONDS` timeout and `NLU_MIN_CONFIDENCE` gate; the model response may include `source` but the backend records its own `nlu_source` on every turn (`model`, `stub_fallback`, or `stub`).

---

## Backend (owned by Person A)

### Endpoint summary

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Service name, links to `/docs` and `/api/health` |
| GET | `/api/health` | Status of food provider, NLU reachability, ASR/TTS mode, fallback policy |
| POST | `/api/session` | Start a voice session: greeting, user, addresses, location, empty cart |
| GET | `/api/session/{session_id}` | Look up a session (cart, stage, addresses, location, last order) |
| PATCH | `/api/session/{session_id}/location` | Switch location by `address_id` or browse `{city, area}` |
| POST | `/api/voice/turn` | One text or audio turn through ASR → NLU → dialogue → TTS |
| GET | `/api/locations` | Serviceable cities, areas, pincodes and restaurant counts |
| GET | `/api/restaurants` | List / filter restaurants (city-aware) |
| GET | `/api/categories` | Cuisine categories with counts (city-aware) |
| GET | `/api/restaurants/{restaurant_id}` | Restaurant details including full menu |
| GET | `/api/restaurants/{restaurant_id}/menu` | Menu items only |
| GET | `/api/search/items` | Search dishes by budget, diet, cuisine, restaurant, city |
| GET | `/api/users/{user_id}` | Profile and saved addresses |
| PATCH | `/api/users/{user_id}` | Update name, phone or preferred language |
| POST | `/api/users/{user_id}/addresses` | Add a saved address |
| PATCH | `/api/users/{user_id}/addresses/{address_id}` | Edit an address or set default |
| DELETE | `/api/users/{user_id}/addresses/{address_id}` | Delete a saved address (keeps at least one) |
| GET | `/api/offers?city=&restaurant_id=&session_id=` | Live offers with eligibility and cart-eligibility |
| GET | `/api/cart/{session_id}` | Current cart + applied offer + live bill |
| POST | `/api/cart/{session_id}/items` | Add item (`{item_id, quantity?}`) |
| PATCH | `/api/cart/{session_id}/items/{item_id}` | Set quantity (`{quantity}`; `0` removes) |
| DELETE | `/api/cart/{session_id}/items/{item_id}` | Remove item |
| POST | `/api/cart/{session_id}/clear` | Empty cart |
| POST | `/api/cart/{session_id}/offer` | Apply an offer code to the cart |
| DELETE | `/api/cart/{session_id}/offer` | Remove the applied offer |
| POST | `/api/orders` | Place order from the session cart (touch checkout) |
| GET | `/api/orders?session_id=…` | Orders placed in a session |
| GET | `/api/orders/{order_id}` | Order details |
| GET | `/api/orders/{order_id}/track` | Order + live tracking timeline |
| WS | `/ws` | Live voice channel (turns, events, language switching) |

Errors: `404` unknown session/item/restaurant/order/address (`{"detail": "..."}`); `400` empty cart, missing/unknown payment mode, no saved address, address in another city, ineligible/invalid offer, provider rejection; `422` FastAPI request validation (including 6-digit pincode).

---

### Health

`GET /api/health` → `200`

```json
{
  "status": "ok",
  "food_provider": {"provider": "mock", "ok": true, "restaurants": 24, "menu_items": 181},
  "nlu": {
    "url": "http://localhost:8001",
    "reachable": false,
    "model_version": "",
    "force_stub": false,
    "last_error": "[Errno 61] Connection refused",
    "stub_available": true
  },
  "asr": {"provider": "none", "configured": false, "browser_fallback": true},
  "tts": {"provider": "browser", "configured": false, "browser_fallback": true},
  "fallbacks": {
    "low_confidence": "clarifying question",
    "model_down": "rule-based stub",
    "asr_empty": "repeat + text input",
    "mcp_unavailable": "mock provider",
    "payment": "explicit confirmation required"
  }
}
```

### Session

`POST /api/session`

```json
{ "language": "en", "user_id": "user-demo-1" }
```

Both fields optional (`language` defaults to `DEFAULT_LANGUAGE`, `user_id` to `DEMO_USER_ID`). Response:

```json
{
  "session_id": "sess-cfa73ea90f65",
  "language": "en",
  "user": {"id": "user-demo-1", "name": "Divya", "phone": "", "preferred_language": "en", "addresses": []},
  "addresses": [{"id": "addr-home", "label": "Home", "line1": "Flat 302", "is_default": true, "...": "..."}],
  "cart": {"session_id": "sess-…", "lines": [], "bill": {"total": 0, "...": "..."}, "item_count": 0, "restaurant_id": null, "restaurant_name": null},
  "greeting": "Hi Divya! What would you like to order today?",
  "location": {"city": "Bengaluru", "area": "Indiranagar", "pincode": "560038", "address_id": "addr-home", "label": "Home", "serviceable": true},
  "ask": null,
  "audio_base64": null,
  "audio_mime": null
}
```

`GET /api/session/{session_id}` → `{"found": true, "session_id", "language", "stage", "last_order_id", "cart", "addresses", "location"}` or `{"found": false}`.

`PATCH /api/session/{session_id}/location` — body `{"address_id": "addr-home"}` or `{"city": "Mysuru", "area": "Vijayanagar"}`. Returns `{"session_id", "location", "addresses", "cart", "restaurant_count"}`; unknown city/area → `400`.

### Voice turn

`POST /api/voice/turn` — body `TurnRequest`:

| Field | Type | Notes |
|---|---|---|
| `session_id` | string \| null | Existing session id |
| `text` | string \| null | Typed utterance |
| `audio_base64` | string \| null | Recorded audio (webm/ogg/wav), base64 |
| `audio_mime` | string | default `audio/webm` |
| `language` | `en\|hi\|kn\|ta\|te\|mixed` \| null | Hint / active language |
| `user_id` | string \| null | Only used when no session exists |

Response `TurnResponse` (`200`):

| Field | Type | Meaning |
|---|---|---|
| `session_id` | string | Session this turn belongs to |
| `transcript` | string | Final text used (from ASR or `text`) |
| `reply` | string | Assistant reply, localised, one question at a time |
| `language` | language | Reply language |
| `intent` | intent | NLU intent for this turn (see `intent-schema.md`) |
| `confidence` | 0–1 | NLU confidence |
| `slots` | object | `dish, quantity, budget, cuisine, diet, restaurant, payment_mode, language` |
| `nlu_source` | `model \| stub_fallback \| stub` | Which NLU produced the result |
| `stage` | string | Dialogue stage after the turn (`idle`, `options`, `quantity`, `payment`, `address`, `confirm`, `placed`, `tracking`) |
| `ask` | string \| null | Current question (`select_option`, `quantity`, `payment`, `confirm_address`, `confirm_order`, `search_food`) — drives quick-reply chips |
| `options` | `SearchOption[]` | Dish suggestions (`{item: MenuItem, restaurant: Restaurant, score}`) |
| `cart` | `Cart` \| null | Cart after the turn (lines + `bill`) |
| `bill` | `Bill` \| null | `{lines: [{key,label,amount}], subtotal, packaging, delivery, platform, gst, total, free_delivery, currency}` |
| `order` | `Order` \| null | Present when an order was placed or tracked |
| `events` | `UIEvent[]` | `{type, payload}` UI instructions (see below) |
| `needs_text_input` | boolean | True when ASR produced nothing — focus text input |
| `audio_base64`, `audio_mime` | string \| null | Server TTS audio when configured |
| `latency_ms` | int | Processing time |

#### UI events

| Event `type` | Payload | Frontend action |
|---|---|---|
| `options` | `{options: SearchOption[]}` | Renders option cards on Home |
| `cart` | `{cart: Cart}` | Cart/bill refresh |
| `select` | `{item_id, restaurant_id}` | Marks chosen option |
| `navigate` | `{page: "restaurant", restaurant_id, item_id}` or `{page: "tracking", order_id}` | Client-side route change |
| `highlight` | `{target: "options"\|"bill", item_id?}` | Highlights option/bill |
| `language` | `{language}` | Updates active language |
| `low_confidence` | `{confidence}` | Clarification happened |
| `no_results` | `{query}` | No dish matched the budget/query |
| `payment` | `{payment_mode: "upi"\|"cod"}` | Payment chosen (syncs checkout UI) |
| `address` | `{address: Address \| null}` | Address being confirmed |
| `order_placed` | `{order: Order}` | Remembers order id, shows placed state |
| `tracking` | `{order: Order}` | Tracking snapshot |
| `input_mode` | `{mode: "text"}` | ASR failed → focus text input |
| `greeting` | `{name}` | Session greeting |

Example turn (voice order):

```bash
curl -s -X POST http://127.0.0.1:8000/api/voice/turn \
  -H 'Content-Type: application/json' \
  -d '{"session_id":"sess-cfa73ea90f65","text":"cash on delivery"}'
```

```json
{
  "session_id": "sess-cfa73ea90f65",
  "transcript": "cash on delivery",
  "reply": "Got it, cash on delivery. Now confirm the delivery address: Home: Flat 302, Sri Krishna Residency, …",
  "language": "en",
  "intent": "choose_payment",
  "confidence": 0.9,
  "slots": {"dish": null, "quantity": null, "budget": null, "cuisine": null, "diet": null, "restaurant": null, "payment_mode": "cod", "language": "en"},
  "nlu_source": "stub_fallback",
  "stage": "address",
  "ask": "confirm_address",
  "options": [],
  "cart": {"...": "..."},
  "bill": {"total": 241, "...": "..."},
  "order": null,
  "events": [
    {"type": "payment", "payload": {"payment_mode": "cod"}},
    {"type": "address", "payload": {"address": {"id": "addr-home", "label": "Home", "...": "..."}}},
    {"type": "cart", "payload": {"cart": {"...": "..."}}}
  ],
  "needs_text_input": false,
  "audio_base64": null,
  "audio_mime": null,
  "latency_ms": 4
}
```

### Locations, profile and addresses

- `GET /api/locations` → `{"cities": [{"name": "Bengaluru", "areas": [{"name": "Indiranagar", "pincode": "560038"}, …], "restaurant_count": 15}, {"name": "Mysuru", …}, {"name": "Mangaluru", …}, {"name": "Hubballi-Dharwad", …}]}`.
- `GET /api/users/{user_id}` → `User` (`id, name, phone, preferred_language, addresses`). The seed `users.json` is overlaid with persisted profiles from SQLite.
- `PATCH /api/users/{user_id}` — body `{"name"?, "phone"?, "preferred_language"?}`; validates name (2–60 chars), phone (10–15 digits, normalised to `+91…` for Indian numbers) and language. Returns the updated `User`; new sessions use the updated greeting/profile.
- `POST /api/users/{user_id}/addresses` — body `{label, line1, line2?, area, city, pincode, is_default?}`; city must be serviceable and locality must match `locations.json`, pincode must be 6 digits. Returns updated `User` with the new `addr-…` address.
- `PATCH /api/users/{user_id}/addresses/{address_id}` — partial edit; `is_default: true` clears default from all others.
- `DELETE /api/users/{user_id}/addresses/{address_id}` — returns updated `User`; deleting the default (or the current session address) promotes the first remaining address; the last address cannot be deleted (`400`).

### Catalogue

- `GET /api/restaurants?city=&q=&cuisine=&veg=&max_cost=&limit=50` → `Restaurant[]` (`id, name, area, city, cuisines, rating, rating_count, delivery_time_min, cost_for_two, veg_only, tags, image`). `city` filters to that serviceable city (Bengaluru 15, Mysuru/Mangaluru/Hubballi-Dharwad 3 each); default limit 50.
- `GET /api/categories?city=` → `{"categories": [{"name": "South Indian", "count": 4}, …]}`
- `GET /api/restaurants/{id}` → `RestaurantWithMenu` (restaurant fields + `menu: MenuItem[]`)
- `GET /api/restaurants/{id}/menu` → `MenuItem[]` (`id, restaurant_id, name, description, price, category, veg, spicy, tags, in_stock`)
- `GET /api/search/items?q=&budget=&diet=veg|non-veg&cuisine=&restaurant_id=&city=&limit=8` → `SearchOption[]`, filtered by **item price ≤ budget** and city when supplied

### Offers

`GET /api/offers?city=&restaurant_id=&session_id=` → `{"offers": [Offer, …]}`. Each `Offer` includes `code, title, description, discount_type (flat|percent), value, max_discount, min_order, cities, cuisines, restaurant_ids, terms, eligible_restaurant_ids` and, when `session_id` is supplied, `cart_eligible` plus a human-readable `reason` if the current cart does not qualify.

`POST /api/cart/{session_id}/offer` — body `{"code": "WELCOME50"}`. Validates the offer against the current cart and restaurant (`400` with a reason when ineligible), sets the single active offer and returns the updated `Cart` with `offer` and discounted `bill`. `DELETE /api/cart/{session_id}/offer` removes it. If the cart later drops below `min_order` or switches restaurant, the offer is cleared automatically.

Offers: `WELCOME50` (₹50 off, min ₹199), `FEAST15` (15% up to ₹120, min ₹599), `BIRYANI20` (20% up to ₹100 on Biryani kitchens, min ₹299), `TIFFIN30` (₹30 off on South Indian/Tiffin kitchens, min ₹149), `MYSURU40` (₹40 off Mysuru kitchens, min ₹249), `COASTAL15` (15% up to ₹90 on Coastal kitchens, min ₹299).

### Cart

All cart endpoints return the full `Cart` (`session_id, lines: CartLine[], offer: Offer|null, bill, item_count, restaurant_id, restaurant_name`). `CartLine = {item_id, name, restaurant_id, restaurant_name, price, quantity, veg}`. `Bill` now includes `discount`, `offer_code`, `offer_title` and an optional `discount` line (`amount` negative) in `lines`; GST is computed on the discounted subtotal. The cart is per session; voice and touch share it.

```bash
curl -X POST http://127.0.0.1:8000/api/cart/$SID/items -H 'Content-Type: application/json' -d '{"item_id":"idli-express-01","quantity":1}'
curl -X PATCH http://127.0.0.1:8000/api/cart/$SID/items/idli-express-01 -H 'Content-Type: application/json' -d '{"quantity":2}'
curl -X DELETE http://127.0.0.1:8000/api/cart/$SID/items/idli-express-01
curl -X POST http://127.0.0.1:8000/api/cart/$SID/offer -H 'Content-Type: application/json' -d '{"code":"WELCOME50"}'
curl -X DELETE http://127.0.0.1:8000/api/cart/$SID/offer
curl -X POST http://127.0.0.1:8000/api/cart/$SID/clear
```

Adding an item from a different restaurant replaces the cart (single-restaurant rule). `quantity` is bounded 1–20 on add and 0–20 on patch.

### Orders & tracking

`POST /api/orders` — body `PlaceOrderRequest`:

| Field | Type | Notes |
|---|---|---|
| `session_id` | string | Required |
| `payment_mode` | `"upi" \| "cod"` \| null | Falls back to the session's chosen payment; if neither exists → `400 "Choose UPI or cash on delivery before placing the order"` |
| `address_id` | string \| null | Must be a saved address in the session's selected city; falls back to the session address, then the default/first address in that city. No address in that city → `400 "Add a delivery address in {city} before placing this order."` |

Returns `Order`:

```json
{
  "id": "ZK-5F94FB",
  "session_id": "sess-…",
  "user_id": "user-demo-1",
  "restaurant_id": "idli-express",
  "restaurant_name": "Idli Express",
  "items": [{"item_id": "idli-express-01", "name": "Idli (2 pcs)", "price": 45, "quantity": 1, "veg": true, "...": "..."}],
  "bill": {"subtotal": 45, "packaging": 6, "delivery": 35, "platform": 1, "gst": 2, "total": 89, "...": "..."},
  "payment_mode": "cod",
  "address": {"id": "addr-home", "label": "Home", "...": "..."},
  "status": "confirmed",
  "placed_at": "2026-12-21T05:30:00+00:00",
  "eta_minutes": 25,
  "tracking": [{"code": "confirmed", "label": "Order confirmed", "at": "2026-12-21T05:30:00+00:00"}]
}
```

The order snapshots the cart's active offer and discounted `bill` (including `discount`, `offer_code`, `offer_title` and the negative discount line); placing an order clears the session cart and active offer.

- `GET /api/orders?session_id=…` → `Order[]` for that session (empty list if `session_id` omitted).
- `GET /api/orders/{order_id}` and `GET /api/orders/{order_id}/track` → `Order` with the latest `status` and `tracking` entries. Stages advance every `TRACKING_STAGE_SECONDS`: `confirmed → preparing → out_for_delivery → delivered`.
- Placing an order clears the session cart and sets `last_order_id`. Unknown id → `404`.

### WebSocket `/ws`

Connect: `ws://127.0.0.1:8000/ws?session_id=<optional>&language=<optional>`. Without `session_id` the server creates a session.

**Server → client**

| `type` | Payload | When |
|---|---|---|
| `session` | `session_id`, `language` | On connect |
| `listening` | — | Immediately after receiving a `turn`, before processing |
| `turn_result` | All `TurnResponse` fields alongside `type` | After the turn completes |
| `language` | `language` | After a `language` message |
| `pong` | — | Reply to `ping` |
| `error` | `message` | Invalid JSON, unknown message type, or unexpected processing error (socket stays open) |

**Client → server**

| `type` | Fields | Notes |
|---|---|---|
| `turn` | `text?`, `audio_base64?`, `audio_mime?`, `language?` (default `turn`) | One utterance |
| `language` | `language` | Switch the active session language |
| `ping` | — | Keepalive |

Example session:

```
→ connect /ws?language=hi
← {"type":"session","session_id":"sess-75c60065287a","language":"hi"}
→ {"type":"turn","text":"idli"}
← {"type":"listening"}
← { "type": "turn_result", "session_id": "sess-…", "transcript": "idli", "reply": "…", "intent": "search_food", "stage": "options", "options": [ … ], "events": [ … ], … }
```

The `turn_result` message is a single JSON object whose `type` is `"turn_result"` plus every `TurnResponse` field at the top level.

---

## Rule
Both sides must match `docs/intent-schema.md` exactly.

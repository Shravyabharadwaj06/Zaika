# API Contract

## Model service (owned by Person B, `ml/serving`)

### POST /predict
Request fields: `text`, `language_hint`, `state` (current_dish, budget, cart, last_question)
Response fields: `intent`, `slots`, `confidence`, `language`

### GET /health
Returns service status and model version.

## Backend (owned by Person A)

| Method | Path | Purpose |
|---|---|---|
| WS | /ws | live voice session and UI events |
| POST | /api/voice/turn | one voice or text turn |
| GET | /api/restaurants | list / search restaurants |
| GET | /api/restaurants/{id}/menu | menu of a restaurant |
| POST | /api/cart | add / update cart |
| POST | /api/orders | place order |
| GET | /api/orders/{id}/track | order status |

## Rule
Both sides must match `docs/intent-schema.md` exactly.

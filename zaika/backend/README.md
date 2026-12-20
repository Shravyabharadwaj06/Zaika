# Backend (Person A)

FastAPI server that runs the conversation.

## Structure
- `app/api/` routes: voice, restaurants, cart, orders, tracking, websocket
- `app/services/asr/` speech-to-text providers
- `app/services/tts/` text-to-speech providers
- `app/services/nlu_client/` calls Person B's model + rule-based fallback
- `app/services/dialogue/` state machine, clarification logic, pricing readout
- `app/services/food_provider/` one interface, `mock` and `swiggy_mcp` implementations
- `app/models/` schemas (order, cart, user)
- `app/db/` database setup and seed
- `app/core/` config, logging
- `tests/` backend tests

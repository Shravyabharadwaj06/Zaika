# Architecture

## Flow
1. Browser captures audio (mic button in the voice panel).
2. Backend sends audio to the ASR service and receives a transcript.
3. Backend `nlu_client` calls the model service `/predict` with text, language and conversation state.
4. Model returns intent, slots and confidence.
5. Dialogue manager decides the next step (ask a question, search, confirm, place order).
6. Food provider (mock or Swiggy MCP) returns restaurants, menus, prices, order status.
7. Backend builds the reply text, sends it to TTS, and pushes UI events over WebSocket.
8. Frontend plays audio, shows the transcript and updates cart, prices and tracking live.

## Components
- frontend (React + Vite + Tailwind)
- backend (FastAPI, WebSocket)
- model service (FastAPI, `ml/serving`)
- data layer (SQLite + `data/mock` seed)
- external: ASR, TTS, optional Swiggy MCP

## Fallbacks
- Low confidence -> clarifying question
- Model service down -> rule-based baseline in nlu_client
- ASR empty -> ask to repeat + text input
- MCP down -> mock provider

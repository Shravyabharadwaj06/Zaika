# Zaika

> Don't navigate. Just speak. We'll take care of the rest.

Zaika is a multilingual, voice-first food ordering assistant built into a Swiggy-style web app. Users discover, compare, order and track food by simply talking, in Hindi, Kannada, English and more.

**Primary audience:** college students (rural / semi-urban, regional-language, budget-conscious, first-gen digital users).
**Expansion:** elderly users, homemakers, first-time internet users.

## How it works

Mic -> ASR -> **NLU model (ml/)** -> Dialogue manager -> Food provider (mock / Swiggy MCP) -> Reply -> TTS -> Live UI update

## Repo layout

| Folder | Owner | Purpose |
|---|---|---|
| `frontend/` | Person A | Swiggy-style React web app + voice assistant panel |
| `backend/` | Person A | FastAPI server: voice turns, dialogue manager, food provider, orders |
| `ml/` | Person B | Dataset, training, evaluation, model serving API |
| `data/mock/` | Person A | Shared seed data (restaurants, menus, users) |
| `tests/` | Both | End-to-end conversation tests |
| `docs/` | Both | Architecture, API contract, intent schema, demo script |
| `scripts/` | Person A | Setup, seed and run helpers |

## Quick start

See `docs/setup.md`.

## Team

- Person A: Product, frontend, backend, voice I/O, integration, demo
- Person B: Data, model training, evaluation, model serving

## Docs

- `docs/architecture.md`
- `docs/api-contract.md`
- `docs/intent-schema.md`
- `docs/setup.md`
- `docs/demo-script.md`
- `docs/git-workflow.md`

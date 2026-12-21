# Git Workflow

## Branches

| Branch | Purpose |
|---|---|
| `main` | Always demo-ready. Protected-ish: changes land through pull requests. |
| `feature/ml-*` | Person B: ML data, training/evaluation, `ml/serving` (e.g. `feature/ml-gemini-mvp`, PR #1). |
| `feature/a-*` | Person A: frontend, backend, voice I/O, integration, docs, scripts (e.g. `feature/a-voice-app`). |
| `feature/frontend-*`, `feature/backend-*`, `fix/*`, `docs/*` | Optional finer-grained branches. |

A separate long-lived `dev` branch is optional; this repo integrates through short-lived feature branches opened directly against `main`. When a `dev` branch exists, feature PRs target `dev` and `dev → main` is merged only for demo-ready states.

## Ownership boundaries

- **Person A** owns `frontend/`, `backend/`, `data/mock/`, `scripts/`, root `README.md`, `docs/` (shared).
- **Person B** owns `ml/` (dataset, training, evaluation, `serving/`).
- Person A does **not** edit files under `ml/`; Person B does **not** edit `frontend/` or `backend/`. Integration happens only through the frozen HTTP contract.

## Contract changes

- `docs/intent-schema.md` is the frozen intent/slot/language contract.
- `docs/api-contract.md` documents the model service (`/predict`, `/health`) and the backend REST/WS API.
- Any change to either requires **approval from both Person A and Person B** and must update the doc in the same PR as the code (and both sides in the same or coordinated PRs).
- Additive changes that do not break existing fields (e.g. a new optional response field) still get documented in the same PR.

## Day-to-day flow

```bash
git checkout main && git pull
git checkout -b feature/<area>-<short-name>

# ... work, run checks ...

git add <files you changed>
git commit -m "<area>: <what and why>"
git push -u origin feature/<area>-<short-name>
# open PR → review → merge into main
```

Checks before opening/pushing a PR (also run in CI by `.github/workflows/ci.yml` on every PR, push to `main`, and manual `workflow_dispatch` — the `smoke` job boots backend + frontend and replays an order via `scripts/smoke_http.py`):

```bash
backend/.venv/bin/python -m pytest tests/backend -q      # 65 passed
(cd frontend && npm run build)                           # tsc --noEmit + vite build
git status --short                                       # no db/dist/node_modules/__pycache__ committed
```

`.gitignore` excludes `backend/.venv`, `frontend/node_modules`, `frontend/dist`, `*.db`, `__pycache__`, `.env`, etc. If `ml/` tests exist, Person B runs them from `ml/`.

## Pull requests & review

- Keep each PR scoped to one feature/area and describe what changed, how it was tested, and any contract impact.
- PR description should list: summary, screenshots/demo notes if UI changed, test commands run, and follow-ups.
- At least one approval from the other person (or the repo maintainer) before merging; resolve comments or note why a suggestion was deferred.
- Prefer **merge commits** (`--merge`, "Create a merge commit") so feature history is preserved — PR #1 (`feature/ml-gemini-mvp`, Person B) was merged this way into `main` as `200881f`. Squash is acceptable for noisy WIP branches if agreed.
- Delete the remote feature branch after merge.

## Commits

- Imperative, prefixed subject lines: `backend: …`, `frontend: …`, `docs: …`, `ml: …`, `chore: …`.
- Use your own GitHub identity for commits and pushes. In this shared-clone setup the active `gh` account may be read-only; Person A's commits and PRs were authored/pushed as `itsdivyaXhiii11` using that account's token (`GH_TOKEN=$(gh auth token --user itsdivyaXhiii11)`) and commit identity `itsdivyaXhiii11 <itsdivyaXhiii11@users.noreply.github.com>`.
- Never commit `.env`, API keys, local databases (`backend/zaika.db`), build output or `node_modules`.

## Release / demo readiness

1. All tests green, frontend build clean, smoke run of `scripts/run_all.sh`.
2. `main` checked out and updated (`git pull`), demo script dry-run done (`docs/demo-script.md`).
3. Backup recording ready; keys/secrets kept in `.env` only.

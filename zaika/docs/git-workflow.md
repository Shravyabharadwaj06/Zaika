# Git Workflow

- Branches: `main` (demo-ready), `dev` (integration), `feature/frontend-*`, `feature/backend-*`, `feature/ml-*`
- Open pull requests into `dev`; merge to `main` only for demo-ready states.
- Person A does not edit `ml/`; Person B does not edit `frontend/` or `backend/`.
- Contract changes (`docs/intent-schema.md`, `docs/api-contract.md`) need both people's approval.

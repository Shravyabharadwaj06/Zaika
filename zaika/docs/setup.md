# Setup

1. Copy `.env.example` to `.env` and fill the keys.
2. Backend: create a virtualenv, install `backend/requirements.txt`, run the server (port 8000).
3. Model service: install `ml/requirements.txt`, run `ml/serving` (port 8001).
4. Frontend: install packages in `frontend/`, run the dev server (port 5173).
5. Seed mock data using `scripts/seed_data.sh`.
6. Or run everything with `docker compose up`.

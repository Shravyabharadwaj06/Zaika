#!/usr/bin/env bash
# One-time local setup. Run from anywhere: scripts/setup.sh
# Creates .env (if missing), a backend virtualenv with backend + model deps,
# and installs frontend npm packages. Never edits ml/ or frontend source files.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [ ! -f .env ]; then
  cp .env.example .env
  echo "==> Created .env from .env.example (edit it to add API keys)"
fi

PYTHON="${PYTHON:-python3}"
VENV="$ROOT/backend/.venv"
if [ ! -x "$VENV/bin/python" ]; then
  echo "==> Creating virtualenv at backend/.venv"
  "$PYTHON" -m venv "$VENV"
fi
VENV_PY="$VENV/bin/python"

echo "==> Installing backend dependencies"
"$VENV_PY" -m pip install --upgrade pip >/dev/null
"$VENV_PY" -m pip install -r backend/requirements.txt

# The same virtualenv is used to run the `ml/serving` NLU service (it only needs
# fastapi, uvicorn, pydantic, python-dotenv and google-genai).
if [ -f ml/requirements.txt ]; then
  echo "==> Installing model-serving dependencies into backend/.venv"
  "$VENV_PY" -m pip install -r ml/requirements.txt
fi

echo "==> Installing frontend dependencies"
(cd frontend && npm install)

cat <<'EOF'

Setup complete.

  scripts/seed_data.sh        # regenerate mock data (optional; data is committed)
  scripts/run_all.sh          # start model :8001, backend :8000, frontend :5173

Then open http://localhost:5173
EOF

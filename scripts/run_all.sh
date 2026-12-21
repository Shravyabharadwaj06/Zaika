#!/usr/bin/env bash
# Starts the whole local demo: model service (8001, optional), backend (8000)
# and frontend dev server (5173). Ctrl-C stops everything.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [ ! -f .env ]; then
  cp .env.example .env
  echo "==> No .env found; copied .env.example to .env"
fi
set -a
# shellcheck disable=SC1091
. "$ROOT/.env"
set +a

if [ -x "$ROOT/backend/.venv/bin/python" ]; then
  PY="$ROOT/backend/.venv/bin/python"
else
  PY="${PYTHON:-python3}"
fi
if [ ! -x "$ROOT/frontend/node_modules/.bin/vite" ]; then
  echo "frontend/node_modules is missing. Run scripts/setup.sh first." >&2
  exit 1
fi

MODEL_PORT="${MODEL_PORT:-8001}"
BACKEND_PORT="${BACKEND_PORT:-8000}"
PIDS=()
cleanup() {
  trap - EXIT INT TERM
  for pid in "${PIDS[@]:-}"; do
    kill "$pid" 2>/dev/null || true
  done
  wait 2>/dev/null || true
}
trap cleanup EXIT INT TERM

# 1) Person B's model service (ml/serving) on :8001. Skipped if its deps are
# not installed; the backend then falls back to the rule-based NLU stub.
if [ "${SKIP_MODEL:-0}" != "1" ] && "$PY" -c "import google.genai" >/dev/null 2>&1; then
  echo "==> Starting model service on http://127.0.0.1:${MODEL_PORT}"
  (cd "$ROOT/ml" && exec "$PY" -m uvicorn serving.main:app --host 0.0.0.0 --port "$MODEL_PORT") &
  PIDS+=("$!")
else
  echo "==> Model service skipped (google-genai not installed or SKIP_MODEL=1)."
  echo "    Backend will use its rule-based NLU fallback (nlu_source=stub_fallback)."
  export NLU_URL="http://127.0.0.1:9"
fi

# 2) Backend on :8000
echo "==> Starting backend on http://127.0.0.1:${BACKEND_PORT}"
(cd "$ROOT/backend" && exec "$PY" -m uvicorn app.main:app --host 0.0.0.0 --port "$BACKEND_PORT") &
PIDS+=("$!")

# 3) Frontend (Vite) on :5173, proxying /api and /ws to the backend
echo "==> Starting frontend on http://localhost:5173"
(cd "$ROOT/frontend" && VITE_DEV_BACKEND="http://127.0.0.1:${BACKEND_PORT}" exec npm run dev) &
PIDS+=("$!")

echo
echo "Zaika is starting:"
echo "  Frontend  http://localhost:5173"
echo "  Backend   http://127.0.0.1:${BACKEND_PORT}/api/health"
echo "  Docs      http://127.0.0.1:${BACKEND_PORT}/docs"
echo "Press Ctrl-C to stop all services."
wait -n 2>/dev/null || wait

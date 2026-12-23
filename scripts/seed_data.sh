#!/usr/bin/env bash
# Regenerates data/mock/*.json from scripts/generate_mock_data.py.
# The output is deterministic and already committed; run this only if you
# change the generator. Pass --reset-db to also delete the local SQLite orders DB.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [ -x "$ROOT/backend/.venv/bin/python" ]; then
  PY="$ROOT/backend/.venv/bin/python"
else
  PY="${PYTHON:-python3}"
fi

"$PY" scripts/generate_mock_data.py

if [ "${1:-}" = "--reset-db" ]; then
  rm -f backend/zaika.db backend/zaika.db-shm backend/zaika.db-wal
  echo "==> Removed local orders database (backend/zaika.db)"
fi

echo "Mock data is in data/mock/ (restaurants, menus, users, fees, locations, offers)."

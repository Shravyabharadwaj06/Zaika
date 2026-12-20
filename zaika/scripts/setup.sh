#!/usr/bin/env bash
# Installs dependencies for all parts. Run from the repo root.
set -e
cp -n .env.example .env || true
(cd backend && pip install -r requirements.txt)
(cd ml && pip install -r requirements.txt)
(cd frontend && npm install)

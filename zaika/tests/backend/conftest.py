"""Shared pytest setup: temp SQLite DB, rule-based NLU stub, no external services."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

_tmp = Path(tempfile.mkdtemp(prefix="zaika-tests-"))
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp / 'test.db'}"
os.environ["NLU_FORCE_STUB"] = "1"
os.environ["ASR_PROVIDER"] = "none"
os.environ["TTS_PROVIDER"] = "none"
os.environ["FOOD_PROVIDER"] = "mock"
os.environ["TRACKING_STAGE_SECONDS"] = "30"


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def new_session(client):
    def _start(language: str = "en") -> dict:
        response = client.post("/api/session", json={"language": language})
        assert response.status_code == 200, response.text
        return response.json()

    return _start


@pytest.fixture()
def send_turn(client):
    def _turn(session_id: str, text: str, language: str | None = None) -> dict:
        payload: dict = {"session_id": session_id, "text": text}
        if language:
            payload["language"] = language
        response = client.post("/api/voice/turn", json=payload)
        assert response.status_code == 200, response.text
        return response.json()

    return _turn

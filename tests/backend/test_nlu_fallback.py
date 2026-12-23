"""NLU client fallback: use the NLU service's /predict first, rule-based stub when it is down."""

from __future__ import annotations

import dataclasses

import httpx
import pytest

from app.config import get_settings
from app.nlu.client import NluClient
from app.schemas import PredictRequest


class _FakeResponse:
    def __init__(self, payload: dict | None = None, status: int = 200) -> None:
        self._payload = payload or {}
        self.status_code = status

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("error", request=None, response=None)  # type: ignore[arg-type]

    def json(self) -> dict:
        return self._payload


def _settings_with(**overrides):
    return dataclasses.replace(get_settings(), **overrides)


def test_model_predict_response_is_used_when_reachable(monkeypatch):
    captured = {}

    class FakeClient:
        def __init__(self, timeout=None):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def post(self, url, json):
            captured["url"] = url
            captured["json"] = json
            return _FakeResponse(
                {"intent": "search_food", "slots": {"dish": "dosa"}, "confidence": 0.93, "language": "kn"}
            )

        def get(self, url):
            return _FakeResponse({"status": "ok", "model_version": "gemini-test"})

    monkeypatch.setattr(httpx, "Client", FakeClient)
    client = NluClient()
    client._settings = _settings_with(nlu_url="http://model.test", nlu_force_stub=False)

    result = client.predict(PredictRequest(text="ದೋಸೆ ಬೇಕು", language_hint="kn"))
    assert result.source == "model"
    assert result.intent == "search_food"
    assert result.slots.dish == "dosa"
    assert result.confidence == 0.93
    assert captured["url"] == "http://model.test/predict"
    # the contract request fields sent to the NLU model service
    assert set(captured["json"]) == {"text", "language_hint", "state"}
    assert set(captured["json"]["state"]) == {"current_dish", "budget", "cart", "last_question"}

    assert client.health().reachable is True


def test_model_down_falls_back_to_rule_based_stub(monkeypatch):
    class DownClient:
        def __init__(self, timeout=None):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def post(self, url, json):
            raise httpx.ConnectError("model service down")

        def get(self, url):
            raise httpx.ConnectTimeout("model service down")

    monkeypatch.setattr(httpx, "Client", DownClient)
    client = NluClient()
    client._settings = _settings_with(nlu_url="http://model.test", nlu_force_stub=False)

    result = client.predict(PredictRequest(text="idli chahiye"))
    assert result.source == "stub_fallback"
    assert result.intent == "search_food"
    assert result.slots.dish == "idli"
    assert result.language == "hi"
    assert client.health().reachable is False


def test_model_error_status_falls_back(monkeypatch):
    class ErrorClient:
        def __init__(self, timeout=None):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def post(self, url, json):
            return _FakeResponse({"detail": "boom"}, status=500)

    monkeypatch.setattr(httpx, "Client", ErrorClient)
    client = NluClient()
    client._settings = _settings_with(nlu_url="http://model.test", nlu_force_stub=False)
    result = client.predict(PredictRequest(text="where is my order"))
    assert result.source == "stub_fallback"
    assert result.intent == "track_order"


def test_force_stub_never_calls_the_model(monkeypatch):
    called = {"post": False}

    class ShouldNotBeCalled:
        def __init__(self, timeout=None):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def post(self, url, json):
            called["post"] = True
            raise AssertionError("model must not be called when force stub is on")

    monkeypatch.setattr(httpx, "Client", ShouldNotBeCalled)
    client = NluClient()
    client._settings = _settings_with(nlu_force_stub=True)
    result = client.predict(PredictRequest(text="dosa"))
    assert result.source == "stub"
    assert called["post"] is False


@pytest.mark.parametrize(
    ("text", "expected_intent"),
    [
        ("cancel", "cancel"),
        ("where is my order", "track_order"),
        ("repeat last order", "repeat_last_order"),
        ("upi", "choose_payment"),
        ("cash on delivery", "choose_payment"),
        ("idli", "search_food"),
        ("no, the cheaper one", "refine_search"),
        ("hello there friend", "unknown"),
    ],
)
def test_stub_matches_contract_shape(text, expected_intent):
    from app.nlu import rule_based

    result = rule_based.predict(PredictRequest(text=text))
    payload = result.model_dump()
    assert set(payload) >= {"intent", "slots", "confidence", "language"}
    assert set(payload["slots"]) == {
        "dish", "quantity", "budget", "cuisine", "diet", "restaurant", "payment_mode", "language",
    }
    assert payload["intent"] == expected_intent
    assert 0 <= payload["confidence"] <= 1

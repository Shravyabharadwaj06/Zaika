import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from serving import engine, main
from serving.config import Settings

client = TestClient(main.app)


def _mock_gemini(monkeypatch, *, parsed=None, error=None):
    calls = []

    class FakeModels:
        def generate_content(self, **kwargs):
            calls.append(kwargs)
            if error is not None:
                raise error
            return SimpleNamespace(parsed=parsed)

    class FakeClient:
        def __init__(self, **kwargs):
            self.models = FakeModels()

    monkeypatch.setattr(
        engine,
        "get_settings",
        lambda: Settings(gemini_api_key="test-key", gemini_model="gemini-test"),
    )
    monkeypatch.setattr(engine.genai, "Client", FakeClient)
    return calls


def _model_response(intent, language, **slots):
    fields = {
        "dish": None,
        "quantity": None,
        "budget": None,
        "cuisine": None,
        "diet": None,
        "restaurant": None,
        "payment_mode": None,
        "language": language,
    }
    fields.update(slots)
    return {
        "intent": intent,
        "slots": fields,
        "confidence": 0.9,
        "language": language,
    }


@pytest.mark.parametrize(
    ("payload", "model_result", "expected_intent", "expected_slots"),
    [
        (
            {"text": "Find dosa", "language_hint": "en"},
            _model_response("search_food", "en", dish="dosa"),
            "search_food",
            {"dish": "dosa"},
        ),
        (
            {"text": "ಒಂದು ದೋಸೆ ಬೇಕು", "language_hint": "kn"},
            _model_response("search_food", "kn", dish="ದೋಸೆ"),
            "search_food",
            {"dish": "ದೋಸೆ"},
        ),
        (
            {"text": "मुझे बिरयानी चाहिए", "language_hint": "hi"},
            _model_response("search_food", "hi", dish="बिरयानी"),
            "search_food",
            {"dish": "बिरयानी"},
        ),
        (
            {"text": "One masala dosa beku", "language_hint": "mixed"},
            _model_response("search_food", "mixed", dish="masala dosa"),
            "search_food",
            {"dish": "masala dosa"},
        ),
        (
            {"text": "Find dosa under 200 rupees", "language_hint": "en"},
            _model_response("search_food", "en", dish="dosa", budget=200),
            "search_food",
            {"budget": 200},
        ),
        (
            {
                "text": "Make it two plates",
                "language_hint": "en",
                "state": {"current_dish": "dosa"},
            },
            _model_response("set_quantity", "en", dish="dosa", quantity=2),
            "set_quantity",
            {"dish": "dosa", "quantity": 2},
        ),
        (
            {
                "text": "Yes",
                "language_hint": "en",
                "state": {"last_question": "Would you like to confirm your order?"},
            },
            _model_response("confirm_order", "en"),
            "confirm_order",
            {},
        ),
        (
            {"text": "Cash on delivery", "language_hint": "en"},
            _model_response("choose_payment", "en", payment_mode="cod"),
            "choose_payment",
            {"payment_mode": "cod"},
        ),
        (
            {"text": "Where is my order?", "language_hint": "en"},
            _model_response("track_order", "en"),
            "track_order",
            {},
        ),
        (
            {"text": "Hmm, maybe", "language_hint": "en"},
            _model_response("unknown", "en"),
            "unknown",
            {},
        ),
    ],
)
def test_predict_returns_mocked_gemini_contract_response(
    monkeypatch, payload, model_result, expected_intent, expected_slots
):
    calls = _mock_gemini(monkeypatch, parsed=model_result)

    response = client.post("/predict", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["intent"] == expected_intent
    assert set(body) == {"intent", "slots", "confidence", "language"}
    assert set(body["slots"]) == {
        "dish",
        "quantity",
        "budget",
        "cuisine",
        "diet",
        "restaurant",
        "payment_mode",
        "language",
    }
    for slot, value in expected_slots.items():
        assert body["slots"][slot] == value
    assert len(calls) == 1


@pytest.mark.parametrize(
    "payload",
    [
        {"language_hint": "en"},
        {"text": "Find dosa", "language_hint": "fr"},
        {"text": "Find dosa", "unexpected": True},
    ],
)
def test_predict_rejects_invalid_requests_without_calling_gemini(monkeypatch, payload):
    calls = _mock_gemini(
        monkeypatch,
        parsed=_model_response("unknown", "en"),
    )

    response = client.post("/predict", json=payload)

    assert response.status_code == 422
    assert calls == []


def test_predict_uses_rule_fallback_when_gemini_api_fails(monkeypatch, caplog):
    _mock_gemini(
        monkeypatch,
        error=engine.errors.APIError(503, {"error": "temporarily unavailable"}),
    )

    response = client.post("/predict", json={"text": "I want dosa"})

    assert response.status_code == 200
    assert response.json()["intent"] == "search_food"
    assert "Rule-based NLU fallback executed reason=api_error" in caplog.text


def test_health_reports_configuration_without_exposing_api_key(monkeypatch):
    secret = "test-key-must-not-be-returned"
    monkeypatch.setattr(
        main,
        "get_settings",
        lambda: Settings(gemini_api_key=secret, gemini_model="gemini-test"),
    )

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "model_version": "gemini-test",
        "gemini_configured": True,
    }
    assert secret not in json.dumps(response.json())


def test_health_uses_fallback_version_without_credentials(monkeypatch):
    monkeypatch.setattr(
        main,
        "get_settings",
        lambda: Settings(gemini_api_key=None, gemini_model="your-gemini-model"),
    )

    response = client.get("/health")

    assert response.json() == {
        "status": "ok",
        "model_version": "rule-based-fallback",
        "gemini_configured": False,
    }


def test_swagger_docs_expose_only_contract_routes():
    assert client.get("/docs").status_code == 200
    openapi = client.get("/openapi.json").json()
    assert set(openapi["paths"]) == {"/health", "/predict"}

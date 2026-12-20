from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from serving import engine
from serving.main import app
from serving.schemas import PredictRequest


@pytest.fixture
def request_factory():
    def create(text: str, **state) -> PredictRequest:
        return PredictRequest(text=text, state=state)

    return create


@pytest.mark.parametrize(
    ("text", "state", "intent", "expected_slot", "expected_value"),
    [
        ("No, I want dosa", {}, "search_food", "dish", "dosa"),
        (
            "Find masala dosa under 200 rupees",
            {},
            "search_food",
            "budget",
            200.0,
        ),
        ("Something cheaper", {"current_dish": "idli"}, "refine_search", "dish", "idli"),
        ("Make it two plates", {"current_dish": "dosa"}, "set_quantity", "quantity", 2),
        ("COD please", {}, "choose_payment", "payment_mode", "cod"),
        ("Same as last time", {}, "repeat_last_order", "dish", None),
        ("The second one", {}, "select_option", "restaurant", None),
        ("Where is my order?", {}, "track_order", "dish", None),
        ("ಒಂದು ದೋಸೆ ಬೇಕು", {}, "search_food", "dish", "ದೋಸೆ"),
    ],
)
def test_fallback_understands_common_requests(
    request_factory, text, state, intent, expected_slot, expected_value
) -> None:
    request = request_factory(text, **state)
    result = engine._rule_based_fallback(request)

    assert result.intent == intent
    assert getattr(result.slots, expected_slot) == expected_value
    if expected_slot == "budget":
        assert result.slots.quantity is None


def test_yes_without_confirmation_context_is_unknown(request_factory) -> None:
    assert engine._rule_based_fallback(request_factory("Yes")).intent == "unknown"


def test_fallback_uses_language_hint(request_factory) -> None:
    request = PredictRequest(text="ಒಂದು ದೋಸೆ ಬೇಕು", language_hint="kn")

    assert engine._rule_based_fallback(request).language == "kn"


def test_missing_credentials_uses_logged_fallback(monkeypatch, caplog, request_factory) -> None:
    monkeypatch.setattr(
        engine,
        "get_settings",
        lambda: SimpleNamespace(gemini_api_key=None, gemini_model="gemini-test"),
    )

    result = engine.predict(request_factory("I want dosa"))

    assert result.intent == "search_food"
    assert "Rule-based NLU fallback executed reason=missing_credentials" in caplog.text


def test_gemini_request_uses_structured_schema(monkeypatch, request_factory) -> None:
    expected = {
        "intent": "search_food",
        "slots": {
            "dish": "dosa",
            "quantity": None,
            "budget": None,
            "cuisine": None,
            "diet": None,
            "restaurant": None,
            "payment_mode": None,
            "language": "en",
        },
        "confidence": 0.9,
        "language": "en",
    }
    captured = {}

    class FakeModels:
        def generate_content(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(parsed=expected)

    class FakeClient:
        def __init__(self, **kwargs):
            captured["client"] = kwargs
            self.models = FakeModels()

    monkeypatch.setattr(
        engine,
        "get_settings",
        lambda: SimpleNamespace(gemini_api_key="test-key", gemini_model="gemini-test"),
    )
    monkeypatch.setattr(engine.genai, "Client", FakeClient)

    result = engine.predict(request_factory("I want dosa"))

    assert result.intent == "search_food"
    assert captured["config"].response_mime_type == "application/json"
    assert captured["config"].response_schema["type"] == "object"
    assert "additionalProperties" not in repr(captured["config"].response_schema)
    assert captured["client"]["http_options"].timeout == engine._GEMINI_TIMEOUT_MS


@pytest.mark.parametrize(
    "exception",
    [ValueError("not JSON"),],
)
def test_invalid_gemini_response_uses_fallback(
    monkeypatch, caplog, request_factory, exception
) -> None:
    class FakeModels:
        def generate_content(self, **kwargs):
            raise exception

    class FakeClient:
        def __init__(self, **kwargs):
            self.models = FakeModels()

    monkeypatch.setattr(
        engine,
        "get_settings",
        lambda: SimpleNamespace(gemini_api_key="test-key", gemini_model="gemini-test"),
    )
    monkeypatch.setattr(engine.genai, "Client", FakeClient)

    result = engine.predict(request_factory("I want dosa"))

    assert result.intent == "search_food"
    assert "Rule-based NLU fallback executed reason=invalid_response" in caplog.text


def test_unresolved_restaurant_is_not_returned(request_factory) -> None:
    response = engine.PredictResponse(
        intent="select_option",
        slots={"restaurant": "invented restaurant"},
        confidence=0.8,
        language="en",
    )

    result = engine._validated_restaurant(response, request_factory("the second one"))

    assert result.slots.restaurant is None


def test_restaurant_is_kept_only_when_present_in_context(request_factory) -> None:
    response = engine.PredictResponse(
        intent="select_option",
        slots={"restaurant": "Udupi House"},
        confidence=0.8,
        language="en",
    )

    result = engine._validated_restaurant(
        response,
        request_factory("the second one", last_question="1. Asha Cafe, 2. Udupi House"),
    )

    assert result.slots.restaurant == "Udupi House"


@pytest.mark.parametrize(
    ("exception", "reason"),
    [
        (TimeoutError("timeout"), "timeout"),
        (engine.HTTPError("connection failed"), "api_error"),
        (engine.errors.APIError(503, {"error": "unavailable"}), "api_error"),
    ],
)
def test_api_failures_use_logged_fallback(
    monkeypatch, caplog, request_factory, exception, reason
) -> None:
    class FakeModels:
        def generate_content(self, **kwargs):
            raise exception

    class FakeClient:
        def __init__(self, **kwargs):
            self.models = FakeModels()

    monkeypatch.setattr(
        engine,
        "get_settings",
        lambda: SimpleNamespace(gemini_api_key="test-key", gemini_model="gemini-test"),
    )
    monkeypatch.setattr(engine.genai, "Client", FakeClient)

    result = engine.predict(request_factory("I want dosa"))

    assert result.intent == "search_food"
    assert f"Rule-based NLU fallback executed reason={reason}" in caplog.text


def test_predict_route_serves_structured_fallback(monkeypatch) -> None:
    monkeypatch.setattr(
        engine,
        "get_settings",
        lambda: SimpleNamespace(gemini_api_key=None, gemini_model="gemini-test"),
    )

    response = TestClient(app).post("/predict", json={"text": "I want dosa"})

    assert response.status_code == 200
    assert response.json()["intent"] == "search_food"

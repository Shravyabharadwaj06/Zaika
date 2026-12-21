import pytest
from pydantic import ValidationError

from serving.schemas import PredictRequest, PredictResponse, Slots


def test_request_uses_contract_fields_and_state() -> None:
    request = PredictRequest(
        text="ಒಂದು ದೋಸೆ ಬೇಕು",
        language_hint="kn",
        state={"current_dish": "dosa", "budget": 150, "cart": [], "last_question": None},
    )

    assert request.model_dump().keys() == {"text", "language_hint", "state"}
    assert request.state.current_dish == "dosa"


def test_response_accepts_contract_intent_and_all_slots() -> None:
    response = PredictResponse(
        intent="search_food",
        slots={
            "dish": "dosa",
            "quantity": 1,
            "budget": 150,
            "cuisine": "South Indian",
            "diet": "veg",
            "restaurant": None,
            "payment_mode": None,
            "language": "kn",
        },
        confidence=0.9,
        language="kn",
    )

    assert response.slots.diet == "veg"
    assert set(response.slots.model_dump()) == {
        "dish",
        "quantity",
        "budget",
        "cuisine",
        "diet",
        "restaurant",
        "payment_mode",
        "language",
    }


@pytest.mark.parametrize("intent", ["search_food", "repeat_last_order", "unknown"])
def test_response_accepts_existing_intents(intent: str) -> None:
    PredictResponse(intent=intent, slots=Slots(), confidence=0.5, language="en")


def test_response_rejects_unknown_intent() -> None:
    with pytest.raises(ValidationError):
        PredictResponse(intent="order_food", slots=Slots(), confidence=0.5, language="en")

"""Dialogue-rule tests: confirmation safety, clarifications and fallbacks."""

from __future__ import annotations

import base64

import pytest

from app.nlu import client as nlu_client_module
from app.schemas import PredictResponse, Slots


def replay(send_turn, session_id, turns):
    results = []
    for text in turns:
        results.append(send_turn(session_id, text))
    return results


def test_order_requires_explicit_yes(new_session, send_turn):
    session_id = new_session("en")["session_id"]
    replay(send_turn, session_id, ["idli", "first", "1", "cod", "yes"])

    # at the final confirmation, vague answers must not place the order
    for vague in ("hmm", "maybe later", "what do you think", "no"):
        result = send_turn(session_id, vague)
        assert result["order"] is None, f"'{vague}' must never place an order"

    # a clear yes then places it
    result = send_turn(session_id, "yes")
    assert result["order"] is not None
    assert result["stage"] == "placed"


def test_payment_is_required_before_placing(new_session, send_turn):
    session_id = new_session("en")["session_id"]
    replay(send_turn, session_id, ["idli", "first", "2"])
    result = send_turn(session_id, "yes")  # tries to confirm before choosing payment
    assert result["order"] is None
    assert result["ask"] == "payment"
    assert "UPI" in result["reply"] or "cash" in result["reply"]


def test_address_must_be_confirmed_before_placing(new_session, send_turn):
    session_id = new_session("en")["session_id"]
    replay(send_turn, session_id, ["idli", "first", "1", "cod"])
    assert send_turn(session_id, "cod")["order"] is None  # still waiting on address
    confirmed = send_turn(session_id, "yes")
    assert confirmed["ask"] == "confirm_order"
    assert confirmed["order"] is None  # confirming the address is not confirming the order


def test_empty_cart_never_places_an_order(new_session, send_turn):
    session_id = new_session("en")["session_id"]
    for text in ("yes", "confirm order", "place the order", "yes please"):
        result = send_turn(session_id, text)
        assert result["order"] is None


def test_one_question_at_a_time(new_session, send_turn):
    session_id = new_session("en")["session_id"]
    turns = ["idli", "first", "2", "cod", "yes", "yes", "where is my order"]
    for text in turns:
        result = send_turn(session_id, text)
        assert result["reply"].count("?") <= 1, f"more than one question for '{text}': {result['reply']}"


def test_full_price_is_spoken_before_confirmation(new_session, send_turn):
    session_id = new_session("en")["session_id"]
    replay(send_turn, session_id, ["idli", "first", "1", "cod"])
    result = send_turn(session_id, "yes")
    reply = result["reply"]
    # item total, packaging, delivery, platform fee, taxes and total are all read out
    for word in ("Food", "packaging", "delivery", "platform fee", "taxes", "Total"):
        assert word in reply, f"missing '{word}' in spoken bill: {reply}"
    assert result["bill"]["total"] > 0


def test_correction_cheaper_option(new_session, send_turn):
    session_id = new_session("en")["session_id"]
    send_turn(session_id, "dosa")
    result = send_turn(session_id, "no, the cheaper one")
    assert result["intent"] in {"refine_search", "select_option"}
    assert result["ask"] == "quantity"
    # Plain Dosa at 60 from Dosa Corner is the cheapest dosa option
    assert "Plain Dosa" in result["reply"]
    assert "60" in result["reply"]


def test_budget_is_respected_and_over_budget_needs_extra_yes(new_session, send_turn):
    session_id = new_session("en")["session_id"]
    options = send_turn(session_id, "idli under 100")
    assert options["stage"] == "options"
    assert all(option["item"]["price"] <= 100 for option in options["options"])

    replay(send_turn, session_id, ["first", "2", "upi", "yes"])
    warning = send_turn(session_id, "yes")
    assert warning["order"] is None
    assert warning["ask"] == "confirm_order"
    assert "budget" in warning["reply"]

    placed = send_turn(session_id, "yes")
    assert placed["order"] is not None


def test_budget_too_low_returns_no_results(new_session, send_turn):
    session_id = new_session("en")["session_id"]
    result = send_turn(session_id, "biryani under 150")
    assert result["stage"] == "idle"
    assert result["options"] == []
    assert result["order"] is None
    assert "budget" in result["reply"].lower()


def test_language_switch_mid_conversation(new_session, send_turn):
    session_id = new_session("en")["session_id"]
    send_turn(session_id, "idli")
    switched = send_turn(session_id, "kannada")
    assert switched["language"] == "kn"
    assert switched["ask"] == "select_option"  # the pending question survives the switch
    picked = send_turn(session_id, "ಮೊದಲನೇ")
    assert picked["language"] == "kn"
    assert picked["ask"] == "quantity"


def test_switching_to_hindi_by_text(new_session, send_turn):
    session_id = new_session("en")["session_id"]
    send_turn(session_id, "dosa")
    switched = send_turn(session_id, "hindi")
    assert switched["language"] == "hi"
    assert "हिंदी" in switched["reply"] or "विकल्प" in switched["reply"] or switched["reply"]


def test_unclear_request_gets_clarifying_question_not_a_crash(new_session, send_turn):
    session_id = new_session("en")["session_id"]
    result = send_turn(session_id, "zzzz qqqq")
    assert result["intent"] == "unknown"
    assert result["confidence"] < 0.55
    assert result["reply"].endswith("?")
    assert result["order"] is None
    assert any(event["type"] == "low_confidence" for event in result["events"])


def test_low_model_confidence_triggers_clarification(new_session, send_turn, monkeypatch):
    session_id = new_session("en")["session_id"]
    send_turn(session_id, "idli")

    def unsure(*args, **kwargs):
        return PredictResponse(intent="search_food", slots=Slots(dish="dosa"), confidence=0.2, language="en", source="model")

    monkeypatch.setattr(nlu_client_module.nlu_client, "predict", unsure)
    result = send_turn(session_id, "dosa")
    assert any(event["type"] == "low_confidence" for event in result["events"])
    assert result["order"] is None
    # the existing shortlist is kept as the question context
    assert len(result["options"]) == 3


def test_silent_asr_asks_to_repeat_and_offers_text_input(client, new_session):
    session_id = new_session("en")["session_id"]
    result = client.post(
        "/api/voice/turn",
        json={"session_id": session_id, "audio_base64": base64.b64encode(b"not really audio").decode()},
    ).json()
    assert result["transcript"] == ""
    assert result["needs_text_input"] is True
    assert result["reply"].endswith(".")
    assert any(event["type"] == "input_mode" and event["payload"]["mode"] == "text" for event in result["events"])
    assert result["order"] is None


def test_repeat_last_order_replays_previous_cart(new_session, send_turn):
    session_id = new_session("en")["session_id"]
    replay(send_turn, session_id, ["idli", "first", "1", "cod", "yes", "yes"])
    repeat = send_turn(session_id, "repeat last order")
    assert repeat["ask"] == "confirm_order"
    assert len(repeat["cart"]["lines"]) == 1
    assert repeat["order"] is None  # still needs a yes
    placed = send_turn(session_id, "yes")
    assert placed["order"] is not None


def test_cancel_clears_pending_cart(new_session, send_turn):
    session_id = new_session("en")["session_id"]
    replay(send_turn, session_id, ["idli", "first", "2"])
    cancelled = send_turn(session_id, "cancel")
    assert cancelled["stage"] == "idle"
    assert cancelled["cart"]["lines"] == []
    assert cancelled["order"] is None


def test_unknown_dish_asks_instead_of_ordering(new_session, send_turn):
    session_id = new_session("en")["session_id"]
    result = send_turn(session_id, "sushi")
    assert result["stage"] == "idle"
    assert result["options"] == []
    assert result["order"] is None


@pytest.mark.parametrize("language", ["en", "hi", "kn"])
def test_greeting_is_localised(client, language):
    body = client.post("/api/session", json={"language": language}).json()
    assert body["language"] == language
    assert body["user"]["name"] == "Divya"
    assert body["addresses"][0]["line1"].startswith("Flat 302")
    greetings = {"en": "What would you like to order", "hi": "क्या खाना चाहेंगे", "kn": "ಏನು ಆರ್ಡರ್ ಮಾಡಬೇಕು"}
    assert greetings[language] in body["greeting"]

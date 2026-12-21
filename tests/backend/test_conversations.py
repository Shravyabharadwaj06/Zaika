"""Replay every sample conversation in tests/conversations/ end to end."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

CONVERSATIONS_DIR = Path(__file__).resolve().parents[1] / "conversations"
FILES = sorted(CONVERSATIONS_DIR.glob("*.json"))


def _check(turn: dict, expect: dict, where: str) -> None:
    if "intent" in expect:
        assert turn["intent"] == expect["intent"], f"{where}: intent {turn['intent']} != {expect['intent']}"
    if "stage" in expect:
        assert turn["stage"] == expect["stage"], f"{where}: stage {turn['stage']} != {expect['stage']}"
    if "language" in expect:
        assert turn["language"] == expect["language"], f"{where}: language {turn['language']} != {expect['language']}"
    if "ask" in expect:
        assert turn["ask"] == expect["ask"], f"{where}: ask {turn['ask']} != {expect['ask']}"
    if "order" in expect:
        placed = turn["order"] is not None
        assert placed is expect["order"], f"{where}: order placed={placed}, expected {expect['order']}"
    if "cart_empty" in expect:
        empty = not turn["cart"]["lines"]
        assert empty is expect["cart_empty"], f"{where}: cart_empty={empty}, expected {expect['cart_empty']}"
    if "needs_text_input" in expect:
        assert turn["needs_text_input"] is expect["needs_text_input"], f"{where}: needs_text_input mismatch"
    if "reply_contains" in expect:
        for needle in expect["reply_contains"]:
            assert needle in turn["reply"], f"{where}: reply missing '{needle}': {turn['reply']}"
    if "events_include" in expect:
        kinds = {event["type"] for event in turn["events"]}
        for kind in expect["events_include"]:
            assert kind in kinds, f"{where}: events {sorted(kinds)} missing '{kind}'"


@pytest.mark.parametrize("path", FILES, ids=[path.stem for path in FILES])
def test_conversation(client, path: Path):
    script = json.loads(path.read_text(encoding="utf-8"))
    response = client.post("/api/session", json={"language": script.get("language", "en")})
    assert response.status_code == 200
    session_id = response.json()["session_id"]

    for index, step in enumerate(script["turns"], start=1):
        payload: dict = {"session_id": session_id}
        if "text" in step:
            payload["text"] = step["text"]
        if "audio_base64" in step:
            payload["audio_base64"] = step["audio_base64"]
        if "language" in step:
            payload["language"] = step["language"]

        turn_response = client.post("/api/voice/turn", json=payload)
        where = f"{path.stem} turn {index} ({step.get('text', '<audio>')!r})"
        assert turn_response.status_code == 200, f"{where}: {turn_response.text}"
        _check(turn_response.json(), step.get("expect", {}), where)

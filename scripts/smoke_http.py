#!/usr/bin/env python3
"""HTTP smoke test used by CI to prove the app actually boots and works.

Talks to a running backend (and optionally the Vite frontend) over real HTTP — no
in-process TestClient — and replays the English happy-path conversation from
`tests/conversations/01_happy_path_english.json`, including placing an order and
tracking it. Exits non-zero with a clear message on the first failure.

Usage:
    python scripts/smoke_http.py
    BACKEND_URL=http://127.0.0.1:8000 FRONTEND_URL=http://127.0.0.1:5173 python scripts/smoke_http.py
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

BACKEND = os.environ.get("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
FRONTEND = os.environ.get("FRONTEND_URL", "").rstrip("/")


def request(method: str, url: str, payload: dict | None = None) -> tuple[int, dict | str]:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"} if data else {},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            body = response.read().decode()
            try:
                return response.status, json.loads(body)
            except json.JSONDecodeError:
                return response.status, body
    except urllib.error.HTTPError as exc:
        body = exc.read().decode()
        try:
            return exc.code, json.loads(body)
        except json.JSONDecodeError:
            return exc.code, body


def wait_for(url: str, label: str, attempts: int = 60) -> None:
    import time

    last_error: Exception | None = None
    for _ in range(attempts):
        try:
            status, _ = request("GET", url)
            if status == 200:
                print(f"ok  {label} reachable at {url}")
                return
        except Exception as exc:  # noqa: BLE001 - surface the last error
            last_error = exc
        time.sleep(1)
    raise SystemExit(f"FAIL  {label} not reachable at {url}: {last_error}")


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"FAIL  {message}")
    print(f"ok  {message}")


def main() -> None:
    print(f"==> backend {BACKEND}" + (f", frontend {FRONTEND}" if FRONTEND else ""))

    wait_for(f"{BACKEND}/api/health", "backend")

    status, health = request("GET", f"{BACKEND}/api/health")
    expect(status == 200 and isinstance(health, dict), "GET /api/health returns 200 JSON")
    assert isinstance(health, dict)
    expect(health.get("status") == "ok", "health status is ok")
    provider = health.get("food_provider") or {}
    expect(provider.get("provider") == "mock", "food provider is mock")
    expect(provider.get("restaurants") == 24, "24 restaurants loaded")
    expect(health.get("nlu", {}).get("stub_available") is True, "rule-based NLU fallback available")

    restaurants = request("GET", f"{BACKEND}/api/restaurants")[1]
    expect(isinstance(restaurants, list) and len(restaurants) == 24, "GET /api/restaurants returns 24 items")

    status, locations = request("GET", f"{BACKEND}/api/locations")
    cities = locations.get("cities", []) if isinstance(locations, dict) else []
    expect(
        status == 200 and {city.get("name") for city in cities} == {
            "Bengaluru", "Mysuru", "Mangaluru", "Hubballi-Dharwad",
        },
        "GET /api/locations returns four serviceable cities",
    )
    status, mysuru = request("GET", f"{BACKEND}/api/restaurants?city=Mysuru")
    expect(
        status == 200 and isinstance(mysuru, list) and len(mysuru) == 3
        and all(item.get("city") == "Mysuru" for item in mysuru),
        "city filter returns the three Mysuru restaurants",
    )
    status, offers = request("GET", f"{BACKEND}/api/offers?city=Bengaluru")
    offer_rows = offers.get("offers", []) if isinstance(offers, dict) else []
    expect(
        status == 200 and len(offer_rows) >= 4 and all(row.get("code") for row in offer_rows),
        "offers endpoint returns live codes for Bengaluru",
    )

    status, session = request("POST", f"{BACKEND}/api/session", {"language": "en"})
    expect(status == 200 and isinstance(session, dict), "POST /api/session starts a session")
    assert isinstance(session, dict)
    session_id = session["session_id"]
    expect(bool(session.get("greeting")), "greeting is non-empty")
    expect(
        (session.get("location") or {}).get("city") == "Bengaluru",
        "new session starts at the saved default location",
    )

    # Replay the English happy path over the real voice-turn endpoint.
    turns: list[tuple[str, str | None]] = [
        ("show me idli", "options"),
        ("first one", "quantity"),
        ("2", "payment"),
        ("cash on delivery", "address"),
        ("yes", "confirm"),
        ("yes", "placed"),
    ]
    order_id: str | None = None
    for text, expected_stage in turns:
        status, turn = request(
            "POST", f"{BACKEND}/api/voice/turn", {"session_id": session_id, "text": text}
        )
        expect(status == 200 and isinstance(turn, dict), f"turn {text!r} accepted")
        assert isinstance(turn, dict)
        stage = turn.get("stage")
        expect(stage == expected_stage, f"turn {text!r} reached stage {expected_stage!r} (got {stage!r})")
        if expected_stage == "confirm":
            reply = (turn.get("reply") or "").lower()
            expect("total" in reply and "yes" in reply, "bill is read out with the total before ordering")
        if expected_stage == "placed":
            order_id = (turn.get("order") or {}).get("id") if isinstance(turn.get("order"), dict) else None
            if not order_id:
                order_id = turn.get("order_id")
            expect(bool(order_id and str(order_id).startswith("ZK-")), "order is placed with a ZK-... id")
            expect(not turn.get("cart", {}).get("lines"), "cart is emptied after placing the order")

    status, track = request("POST", f"{BACKEND}/api/voice/turn", {"session_id": session_id, "text": "where is my order"})
    expect(status == 200 and isinstance(track, dict), "tracking turn accepted")
    assert isinstance(track, dict)
    expect(track.get("stage") == "tracking", "tracking turn moves the session to tracking")

    status, tracked = request("GET", f"{BACKEND}/api/orders/{order_id}/track")
    expect(status == 200 and isinstance(tracked, dict), "GET /api/orders/{id}/track returns the order")
    assert isinstance(tracked, dict)
    stages = [stage.get("code") for stage in tracked.get("tracking", [])]
    expect(
        stages == ["confirmed", "preparing", "out_for_delivery", "delivered"],
        "tracking timeline is confirmed -> preparing -> out_for_delivery -> delivered",
    )

    if FRONTEND:
        wait_for(f"{FRONTEND}/", "frontend")
        status, page = request("GET", f"{FRONTEND}/")
        expect(status == 200 and isinstance(page, str) and '<div id="root">' in page, "frontend serves the app shell")
        status, proxied = request("GET", f"{FRONTEND}/api/health")
        expect(
            status == 200 and isinstance(proxied, dict) and proxied.get("status") == "ok",
            "frontend proxies /api/health to the backend",
        )

    print(f"\nPASS  app boots and completes an order over HTTP (order {order_id})")


if __name__ == "__main__":
    main()

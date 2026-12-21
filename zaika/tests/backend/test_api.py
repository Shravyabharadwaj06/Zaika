"""REST + WebSocket API tests against the mock provider and NLU stub."""

from __future__ import annotations

import json


def test_health_reports_provider_nlu_and_fallbacks(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["food_provider"]["provider"] == "mock"
    assert body["food_provider"]["restaurants"] == 15
    assert body["food_provider"]["menu_items"] >= 100
    assert body["nlu"]["stub_available"] is True
    assert set(body["fallbacks"]) == {
        "low_confidence", "model_down", "asr_empty", "mcp_unavailable", "payment",
    }


def test_catalogue_endpoints(client):
    restaurants = client.get("/api/restaurants").json()
    assert len(restaurants) == 15
    assert {"id", "name", "area", "cuisines", "rating", "delivery_time_min", "cost_for_two"} <= set(restaurants[0])

    south = client.get("/api/restaurants", params={"cuisine": "South Indian"}).json()
    assert south and all("South Indian" in r["cuisines"] for r in south)

    veg_only = client.get("/api/restaurants", params={"veg": True}).json()
    assert veg_only and all(r["veg_only"] for r in veg_only)

    searched = client.get("/api/restaurants", params={"q": "udupi"}).json()
    assert [r["id"] for r in searched] == ["udupi-sagar"]

    detail = client.get("/api/restaurants/dosa-corner").json()
    assert detail["name"] == "Dosa Corner"
    assert any(item["name"] == "Masala Dosa" for item in detail["menu"])

    menu = client.get("/api/restaurants/idli-express/menu").json()
    assert len(menu) == len([i for i in menu if i["restaurant_id"] == "idli-express"]) == 8

    assert client.get("/api/restaurants/does-not-exist").status_code == 404
    assert client.get("/api/restaurants/does-not-exist/menu").status_code == 404

    categories = client.get("/api/categories").json()["categories"]
    assert any(category["name"] == "South Indian" for category in categories)


def test_item_search_respects_budget_and_diet(client):
    options = client.get("/api/search/items", params={"q": "idli", "budget": 100, "limit": 10}).json()
    assert options
    assert all(option["item"]["price"] <= 100 for option in options)

    veg = client.get("/api/search/items", params={"q": "biryani", "diet": "veg", "limit": 10}).json()
    assert veg and all(option["item"]["veg"] for option in veg)

    non_veg = client.get("/api/search/items", params={"q": "biryani", "diet": "non-veg", "limit": 10}).json()
    assert non_veg and all(not option["item"]["veg"] for option in non_veg)

    assert client.get("/api/search/items", params={"q": "sushi"}).json() == []


def test_cart_crud_keeps_bill_live(client, new_session):
    session_id = new_session("en")["session_id"]
    item = client.get("/api/restaurants/idli-express/menu").json()[0]

    cart = client.post(f"/api/cart/{session_id}/items", json={"item_id": item["id"], "quantity": 1}).json()
    assert cart["item_count"] == 1
    assert cart["bill"]["total"] == 89  # 45 + 6 + 35 + 1 + 2

    cart = client.post(f"/api/cart/{session_id}/items", json={"item_id": item["id"], "quantity": 1}).json()
    assert cart["item_count"] == 2
    assert len(cart["lines"]) == 1 and cart["lines"][0]["quantity"] == 2

    cart = client.patch(f"/api/cart/{session_id}/items/{item['id']}", json={"quantity": 3}).json()
    assert cart["lines"][0]["quantity"] == 3
    assert cart["bill"]["subtotal"] == 135

    cart = client.delete(f"/api/cart/{session_id}/items/{item['id']}").json()
    assert cart["lines"] == [] and cart["bill"]["total"] == 0

    client.post(f"/api/cart/{session_id}/items", json={"item_id": item["id"]})
    assert client.post(f"/api/cart/{session_id}/clear").json()["lines"] == []
    assert client.get("/api/cart/unknown-session").status_code == 404
    assert client.post(f"/api/cart/{session_id}/items", json={"item_id": "nope"}).status_code == 404


def test_touch_cart_updates_are_visible_to_voice(client, new_session, send_turn):
    session_id = new_session("en")["session_id"]
    item = client.get("/api/restaurants/idli-express/menu").json()[0]
    client.post(f"/api/cart/{session_id}/items", json={"item_id": item["id"], "quantity": 1})

    turn = send_turn(session_id, "how much is my cart")
    assert turn["cart"]["item_count"] == 1
    assert turn["bill"]["total"] == 89


def test_place_order_track_and_get(client, new_session):
    session_id = new_session("en")["session_id"]
    item = client.get("/api/restaurants/dosa-corner/menu").json()[2]
    client.post(f"/api/cart/{session_id}/items", json={"item_id": item["id"], "quantity": 1})

    # no payment mode -> rejected, never auto-charged
    assert client.post("/api/orders", json={"session_id": session_id}).status_code == 400

    order = client.post("/api/orders", json={"session_id": session_id, "payment_mode": "cod"}).json()
    assert order["id"].startswith("ZK-")
    assert order["payment_mode"] == "cod"
    assert order["status"] == "confirmed"
    assert order["address"]["label"] == "Home"
    assert order["address"]["pincode"] == "560038"
    assert order["bill"]["total"] > 0

    tracked = client.get(f"/api/orders/{order['id']}/track").json()
    assert tracked["id"] == order["id"]
    assert [stage["code"] for stage in tracked["tracking"]] == [
        "confirmed", "preparing", "out_for_delivery", "delivered",
    ]
    assert tracked["tracking"][0]["at"] is not None
    assert client.get(f"/api/orders/{order['id']}").json()["id"] == order["id"]
    assert client.get("/api/orders/ZK-NOPE/track").status_code == 404

    # placing again with an empty cart fails
    assert client.post("/api/orders", json={"session_id": session_id, "payment_mode": "cod"}).status_code == 400


def test_orders_list_for_session_and_unknown_session(client, new_session):
    session_id = new_session("en")["session_id"]
    item = client.get("/api/restaurants/idli-express/menu").json()[0]
    client.post(f"/api/cart/{session_id}/items", json={"item_id": item["id"]})
    order = client.post("/api/orders", json={"session_id": session_id, "payment_mode": "upi"}).json()
    listed = client.get("/api/orders", params={"session_id": session_id}).json()
    assert [o["id"] for o in listed] == [order["id"]]
    assert client.post("/api/orders", json={"session_id": "nope", "payment_mode": "upi"}).status_code == 404


def test_websocket_voice_turn_roundtrip(client):
    with client.websocket_connect("/ws?language=en") as socket:
        hello = socket.receive_json()
        assert hello["type"] == "session"
        session_id = hello["session_id"]

        socket.send_text(json.dumps({"type": "ping"}))
        assert socket.receive_json()["type"] == "pong"

        socket.send_text(json.dumps({"type": "turn", "text": "show me idli"}))
        assert socket.receive_json()["type"] == "listening"
        result = socket.receive_json()
        assert result["type"] == "turn_result"
        assert result["intent"] == "search_food"
        assert result["stage"] == "options"
        assert len(result["options"]) >= 1
        assert any(event["type"] == "options" for event in result["events"])

        socket.send_text(json.dumps({"type": "language", "language": "kn"}))
        assert socket.receive_json() == {"type": "language", "language": "kn"}

        socket.send_text(json.dumps({"type": "turn", "text": "ಮೊದಲನೇ"}))
        socket.receive_json()  # listening
        picked = socket.receive_json()
        assert picked["language"] == "kn"
        assert picked["intent"] == "select_option"
        assert picked["ask"] == "quantity"
        assert session_id == picked["session_id"]

        socket.send_text(json.dumps({"type": "bogus"}))
        assert socket.receive_json()["type"] == "error"

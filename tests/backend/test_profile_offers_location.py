"""End-to-end API coverage for locations, profile, saved addresses and offers."""

from __future__ import annotations

import math


def _restore_addresses(client, user_id: str, original_ids: set[str], default_id: str | None) -> None:
    current = client.get(f"/api/users/{user_id}").json()
    for address in list(current.get("addresses", [])):
        if address["id"] not in original_ids:
            client.delete(f"/api/users/{user_id}/addresses/{address['id']}")
    if default_id:
        client.patch(f"/api/users/{user_id}/addresses/{default_id}", json={"is_default": True})


def test_locations_and_city_filtered_catalogue(client):
    cities = client.get("/api/locations").json()["cities"]
    by_name = {city["name"]: city for city in cities}
    assert set(by_name) == {"Bengaluru", "Mysuru", "Mangaluru", "Hubballi-Dharwad"}
    assert by_name["Bengaluru"]["restaurant_count"] == 15
    assert by_name["Mysuru"]["restaurant_count"] == 3
    assert by_name["Mangaluru"]["restaurant_count"] == 3
    assert by_name["Hubballi-Dharwad"]["restaurant_count"] == 3
    assert all(area["pincode"] for city in cities for area in city["areas"])

    for city, count in (("Bengaluru", 15), ("Mysuru", 3), ("Mangaluru", 3), ("Hubballi-Dharwad", 3)):
        restaurants = client.get("/api/restaurants", params={"city": city}).json()
        assert len(restaurants) == count
        assert all(restaurant["city"] == city for restaurant in restaurants)

    mysuru_items = client.get("/api/search/items", params={"q": "idli", "city": "Mysuru", "limit": 10}).json()
    assert mysuru_items
    assert all(option["restaurant"]["city"] == "Mysuru" for option in mysuru_items)

    categories = client.get("/api/categories", params={"city": "Mysuru"}).json()["categories"]
    names = {category["name"] for category in categories}
    assert "Biryani" in names and "South Indian" in names


def test_voice_search_respects_browsing_city(client, new_session, send_turn):
    session = new_session("en")
    session_id = session["session_id"]
    assert session["location"]["city"] == "Bengaluru"

    moved = client.patch(
        f"/api/session/{session_id}/location", json={"city": "Mysuru", "area": "Vijayanagar"}
    )
    assert moved.status_code == 200
    body = moved.json()
    assert body["location"]["address_id"] is None
    assert body["location"]["city"] == "Mysuru"
    assert body["location"]["area"] == "Vijayanagar"
    assert body["restaurant_count"] == 3

    turn = send_turn(session_id, "show me idli")
    assert turn["stage"] == "options"
    assert turn["options"]
    mysuru_ids = {
        r["id"] for r in client.get("/api/restaurants", params={"city": "Mysuru"}).json()
    }
    assert all(option["restaurant"]["id"] in mysuru_ids for option in turn["options"])
    assert all(option["restaurant"]["city"] == "Mysuru" for option in turn["options"])

    invalid_city = client.patch(
        f"/api/session/{session_id}/location", json={"city": "Chennai", "area": "T Nagar"}
    )
    assert invalid_city.status_code == 400
    invalid_area = client.patch(
        f"/api/session/{session_id}/location", json={"city": "Mysuru", "area": "Not A Real Area"}
    )
    assert invalid_area.status_code == 400


def test_profile_update_persists_into_new_sessions_and_restores(client, new_session):
    user_id = "user-demo-1"
    original = client.get(f"/api/users/{user_id}").json()
    try:
        assert client.patch(f"/api/users/{user_id}", json={"name": "A"}).status_code == 400
        assert client.patch(f"/api/users/{user_id}", json={"phone": "12345"}).status_code == 400

        updated = client.patch(
            f"/api/users/{user_id}",
            json={"name": "Divya Rao", "phone": "+91 98765 43210", "preferred_language": "hi"},
        )
        assert updated.status_code == 200
        body = updated.json()
        assert body["name"] == "Divya Rao"
        assert body["phone"] == "+919876543210"
        assert body["preferred_language"] == "hi"
        assert len(body["addresses"]) == len(original["addresses"])

        fresh = new_session("en")
        assert fresh["user"]["name"] == "Divya Rao"
        assert "Divya" in fresh["greeting"]
        assert fresh["user"]["preferred_language"] == "hi"
    finally:
        restored = client.patch(
            f"/api/users/{user_id}",
            json={
                "name": original["name"],
                "phone": original["phone"],
                "preferred_language": original["preferred_language"],
            },
        )
        assert restored.status_code == 200
        assert restored.json()["name"] == original["name"]


def test_address_crud_defaults_and_validation(client, new_session):
    user_id = "user-demo-1"
    original = client.get(f"/api/users/{user_id}").json()
    original_ids = {address["id"] for address in original["addresses"]}
    default_id = next((a["id"] for a in original["addresses"] if a["is_default"]), None)
    created_ids: list[str] = []
    try:
        bad_pin = client.post(
            f"/api/users/{user_id}/addresses",
            json={
                "label": "Bad", "line1": "Flat 1, Test", "area": "Kadri", "city": "Mangaluru",
                "pincode": "123", "is_default": False,
            },
        )
        assert bad_pin.status_code == 422
        bad_city = client.post(
            f"/api/users/{user_id}/addresses",
            json={
                "label": "Bad", "line1": "Flat 1, Test", "area": "T Nagar", "city": "Chennai",
                "pincode": "600017", "is_default": False,
            },
        )
        assert bad_city.status_code == 400

        added = client.post(
            f"/api/users/{user_id}/addresses",
            json={
                "label": "Beach Flat", "line1": "Flat 5, Sea Breeze", "line2": "Lighthouse Road",
                "area": "Kadri", "city": "mangaluru", "pincode": "575003", "is_default": False,
            },
        )
        assert added.status_code == 200, added.text
        added_body = added.json()
        new_address = added_body["addresses"][-1]
        created_ids.append(new_address["id"])
        assert new_address["id"].startswith("addr-")
        assert new_address["city"] == "Mangaluru"
        assert len(added_body["addresses"]) == len(original["addresses"]) + 1

        updated = client.patch(
            f"/api/users/{user_id}/addresses/{new_address['id']}",
            json={"line1": "Flat 6, Sea Breeze", "is_default": True},
        )
        assert updated.status_code == 200
        addresses = updated.json()["addresses"]
        defaults = [address for address in addresses if address["is_default"]]
        assert len(defaults) == 1 and defaults[0]["id"] == new_address["id"]
        assert next(a for a in addresses if a["id"] == new_address["id"])["line1"] == "Flat 6, Sea Breeze"

        assert client.patch(
            f"/api/users/{user_id}/addresses/{new_address['id']}", json={"pincode": "57500"}
        ).status_code == 422
        assert client.patch(
            f"/api/users/user-demo-1/addresses/addr-missing", json={"line1": "Nope"}
        ).status_code == 404

        session = new_session("en")
        current_location = session["location"]
        assert current_location["address_id"] == new_address["id"]  # new default drives new sessions
        assert current_location["city"] == "Mangaluru"
        assert any(a["id"] == new_address["id"] for a in session["addresses"])

        deleted = client.delete(f"/api/users/{user_id}/addresses/{new_address['id']}")
        assert deleted.status_code == 200
        after_delete = deleted.json()["addresses"]
        assert all(address["id"] != new_address["id"] for address in after_delete)
        assert len([a for a in after_delete if a["is_default"]]) == 1
        assert all(address["id"] in original_ids for address in after_delete)
        created_ids.clear()
    finally:
        if created_ids:
            current = client.get(f"/api/users/{user_id}").json()
            for address in list(current["addresses"]):
                if address["id"] not in original_ids:
                    client.delete(f"/api/users/{user_id}/addresses/{address['id']}")
        if default_id:
            client.patch(f"/api/users/{user_id}/addresses/{default_id}", json={"is_default": True})


def test_offer_apply_bill_order_and_cart_invalidation(client, new_session, send_turn):
    session_id = new_session("en")["session_id"]
    menu = client.get("/api/restaurants/mysuru-tiffin-house").json()["menu"]
    expensive = max(menu, key=lambda item: item["price"])
    quantity = math.ceil(270 / expensive["price"])
    assert quantity <= 20

    cart = client.post(
        f"/api/cart/{session_id}/items", json={"item_id": expensive["id"], "quantity": quantity}
    ).json()
    subtotal = cart["bill"]["subtotal"]
    assert subtotal >= 249 and cart["offer"] is None

    listed = client.get("/api/offers", params={"city": "Mysuru", "session_id": session_id}).json()["offers"]
    mysuru_offer = next(offer for offer in listed if offer["code"] == "MYSURU40")
    assert mysuru_offer["cart_eligible"] is True
    assert mysuru_offer["eligible_restaurant_ids"]
    assert all(rid.startswith(("mysuru-", "cauvery-")) for rid in mysuru_offer["eligible_restaurant_ids"])
    biryani = next(offer for offer in listed if offer["code"] == "BIRYANI20")
    assert biryani["cart_eligible"] is False and "Biryani" in biryani["reason"]

    assert client.post(f"/api/cart/{session_id}/offer", json={"code": "NOPE"}).status_code == 400
    rejected = client.post(f"/api/cart/{session_id}/offer", json={"code": "BIRYANI20"})
    assert rejected.status_code == 400
    assert "BIRYANI20" in rejected.json()["detail"]

    applied = client.post(f"/api/cart/{session_id}/offer", json={"code": "MYSURU40"})
    assert applied.status_code == 200, applied.text
    applied_body = applied.json()
    assert applied_body["offer"]["code"] == "MYSURU40"
    assert applied_body["bill"]["discount"] == 40
    assert applied_body["bill"]["offer_code"] == "MYSURU40"
    discount_line = next(line for line in applied_body["bill"]["lines"] if line["key"] == "discount")
    assert discount_line["amount"] == -40
    taxable = subtotal - 40
    expected_gst = round(taxable * 5 / 100)
    assert applied_body["bill"]["gst"] == expected_gst
    expected_total = (
        subtotal - 40 + applied_body["bill"]["packaging"] + applied_body["bill"]["delivery"]
        + applied_body["bill"]["platform"] + expected_gst
    )
    assert applied_body["bill"]["total"] == expected_total

    voice_bill = send_turn(session_id, "how much is my cart")
    assert voice_bill["bill"]["discount"] == 40
    assert voice_bill["cart"]["offer"]["code"] == "MYSURU40"
    assert voice_bill["bill"]["total"] == expected_total

    # Dropping below the minimum invalidates the offer automatically.
    lowered = client.patch(
        f"/api/cart/{session_id}/items/{expensive['id']}", json={"quantity": 1}
    ).json()
    assert lowered["offer"] is None
    assert lowered["bill"]["discount"] == 0
    assert "discount" not in [line["key"] for line in lowered["bill"]["lines"]]

    # Re-add quantity and offer, choose the saved Mysuru address, then place the order.
    restored = client.patch(
        f"/api/cart/{session_id}/items/{expensive['id']}", json={"quantity": quantity}
    ).json()
    assert restored["bill"]["subtotal"] == subtotal
    assert client.post(f"/api/cart/{session_id}/offer", json={"code": "MYSURU40"}).status_code == 200

    moved = client.patch(f"/api/session/{session_id}/location", json={"address_id": "addr-mysuru"})
    assert moved.status_code == 200
    assert moved.json()["location"]["city"] == "Mysuru"
    assert moved.json()["cart"]["offer"]["code"] == "MYSURU40"

    order = client.post(f"/api/orders", json={"session_id": session_id, "payment_mode": "cod"})
    assert order.status_code == 200, order.text
    order_body = order.json()
    assert order_body["address"]["id"] == "addr-mysuru"
    assert order_body["address"]["city"] == "Mysuru"
    assert order_body["bill"]["discount"] == 40
    assert order_body["bill"]["offer_code"] == "MYSURU40"
    assert order_body["bill"]["total"] == expected_total
    assert "discount" in [line["key"] for line in order_body["bill"]["lines"]]

    after = client.get(f"/api/cart/{session_id}").json()
    assert after["lines"] == [] and after["offer"] is None and after["bill"]["discount"] == 0

    # A fresh item in the same session does not inherit the used offer.
    fresh_cart = client.post(
        f"/api/cart/{session_id}/items", json={"item_id": expensive["id"], "quantity": 1}
    ).json()
    assert fresh_cart["offer"] is None and fresh_cart["bill"]["discount"] == 0


def test_order_requires_saved_address_in_selected_city_then_succeeds(client, new_session):
    user_id = "user-demo-1"
    original = client.get(f"/api/users/{user_id}").json()
    original_ids = {address["id"] for address in original["addresses"]}
    default_id = next((a["id"] for a in original["addresses"] if a["is_default"]), None)
    new_address_id: str | None = None
    try:
        session_id = new_session("en")["session_id"]
        moved = client.patch(
            f"/api/session/{session_id}/location", json={"city": "Mangaluru", "area": "Kadri"}
        )
        assert moved.status_code == 200
        menu = client.get("/api/restaurants/kadali-kitchen").json()["menu"]
        item = menu[0]
        client.post(f"/api/cart/{session_id}/items", json={"item_id": item["id"], "quantity": 1})

        blocked = client.post("/api/orders", json={"session_id": session_id, "payment_mode": "cod"})
        assert blocked.status_code == 400
        assert "Add a delivery address in Mangaluru" in blocked.json()["detail"]

        added = client.post(
            f"/api/users/{user_id}/addresses",
            json={
                "label": "Beach Flat", "line1": "Flat 5, Sea Breeze", "line2": "Lighthouse Road",
                "area": "Kadri", "city": "Mangaluru", "pincode": "575003", "is_default": False,
            },
        )
        assert added.status_code == 200
        new_address_id = added.json()["addresses"][-1]["id"]
        assert new_address_id not in original_ids

        selected = client.patch(
            f"/api/session/{session_id}/location", json={"address_id": new_address_id}
        )
        assert selected.status_code == 200
        assert selected.json()["location"]["city"] == "Mangaluru"

        order = client.post(
            "/api/orders",
            json={"session_id": session_id, "payment_mode": "upi", "address_id": new_address_id},
        )
        assert order.status_code == 200, order.text
        body = order.json()
        assert body["address"]["city"] == "Mangaluru"
        assert body["payment_mode"] == "upi"
        assert body["bill"]["total"] > 0
    finally:
        if new_address_id:
            client.delete(f"/api/users/{user_id}/addresses/{new_address_id}")
        if default_id:
            client.patch(f"/api/users/{user_id}/addresses/{default_id}", json={"is_default": True})

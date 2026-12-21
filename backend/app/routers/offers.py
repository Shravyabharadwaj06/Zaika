"""Live offers listing with city, restaurant and cart eligibility metadata."""

from __future__ import annotations

from fastapi import APIRouter, Query

from .. import deps
from ..dialogue.session import session_store
from ..offers import list_offers, offer_applies_to_restaurant, validate_offer
from ..services.session_service import build_cart

router = APIRouter(prefix="/api", tags=["offers"])


@router.get("/offers")
def get_offers(
    city: str | None = Query(default=None),
    restaurant_id: str | None = Query(default=None),
    session_id: str | None = Query(default=None),
) -> dict:
    city_key = (city or "").strip().lower()
    restaurants = deps.provider.list_restaurants(limit=100, city=city or None)
    if restaurant_id:
        restaurants = [r for r in restaurants if r.id == restaurant_id]

    session = session_store.get(session_id) if session_id else None
    cart = build_cart(session, deps.provider) if session else None
    cart_restaurant = (
        deps.provider.get_restaurant(session.cart[0].restaurant_id)
        if session and session.cart
        else None
    )

    payload = []
    for offer in list_offers():
        if offer.cities and city_key and not any(c.lower() == city_key for c in offer.cities):
            continue
        eligible_ids = [r.id for r in restaurants if offer_applies_to_restaurant(offer, r)]
        if (city_key or restaurant_id) and not eligible_ids:
            continue
        row = offer.model_dump(mode="json")
        row["eligible_restaurant_ids"] = eligible_ids
        if cart is None:
            row["cart_eligible"] = None
            row["reason"] = None
        elif cart.offer and cart.offer.code == offer.code:
            row["cart_eligible"] = True
            row["reason"] = "Applied to your cart."
        elif not cart.lines:
            row["cart_eligible"] = False
            row["reason"] = "Add items to your cart to use this offer."
        else:
            reason = validate_offer(offer, cart.lines, cart_restaurant)
            row["cart_eligible"] = reason is None
            row["reason"] = reason
        payload.append(row)

    # Active and eligible offers float to the top; within each group keep file order.
    payload.sort(key=lambda row: (0 if row["cart_eligible"] else 1 if row["cart_eligible"] is None else 2))
    return {"offers": payload, "city": city, "session_id": session_id}

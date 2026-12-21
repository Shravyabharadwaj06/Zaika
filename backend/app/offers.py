"""Offer/coupon validation shared by cart, orders and the voice checkout."""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path

from .config import get_settings
from .schemas import CartLine, Offer, Restaurant


@lru_cache(maxsize=1)
def load_offers() -> tuple[Offer, ...]:
    path = Path(get_settings().data_dir) / "offers.json"
    try:
        rows = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return ()
    return tuple(Offer.model_validate(row) for row in rows)


def list_offers() -> list[Offer]:
    return list(load_offers())


def get_offer(code: str | None) -> Offer | None:
    if not code:
        return None
    wanted = code.strip().upper()
    return next((offer for offer in load_offers() if offer.code.upper() == wanted), None)


def offer_applies_to_restaurant(offer: Offer, restaurant: Restaurant) -> bool:
    if offer.restaurant_ids and restaurant.id not in offer.restaurant_ids:
        return False
    if offer.cities and restaurant.city not in offer.cities:
        return False
    if offer.cuisines:
        wanted = {name.strip().lower() for name in offer.cuisines}
        offered = {name.strip().lower() for name in restaurant.cuisines}
        if not wanted & offered:
            return False
    return True


def validate_offer(offer: Offer, lines: list[CartLine], restaurant: Restaurant | None) -> str | None:
    """Return a human-readable reason when the offer cannot be used, else None."""
    if not lines:
        return "Add items to your cart before applying an offer."
    if restaurant is None:
        return "This restaurant is not available right now."

    if offer.restaurant_ids and restaurant.id not in offer.restaurant_ids:
        return f"{offer.code} is not available at {restaurant.name}."
    if offer.cities and restaurant.city not in offer.cities:
        return f"{offer.code} is only available on orders in {', '.join(offer.cities)}."
    if offer.cuisines:
        wanted = {name.strip().lower() for name in offer.cuisines}
        offered = {name.strip().lower() for name in restaurant.cuisines}
        if not wanted & offered:
            return f"{offer.code} is valid on {', '.join(offer.cuisines)} orders only."

    subtotal = sum(line.price * line.quantity for line in lines)
    if subtotal < offer.min_order:
        missing = math.ceil(offer.min_order - subtotal)
        return f"Add ₹{missing} more to use {offer.code} (minimum order ₹{int(offer.min_order)})."
    return None

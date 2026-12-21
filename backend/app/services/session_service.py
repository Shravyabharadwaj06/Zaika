"""Session helpers shared by REST, WebSocket and the voice service."""

from __future__ import annotations

from ..config import get_settings
from ..dialogue.session import Session, session_store
from ..i18n import normalize_language
from ..offers import get_offer, validate_offer
from ..pricing import compute_bill
from ..providers.base import FoodProvider
from ..schemas import Cart, Offer, TurnRequest, User


def resolve_session(payload: TurnRequest, provider: FoodProvider) -> Session:
    settings = get_settings()
    user_id = payload.user_id or settings.demo_user_id
    if payload.session_id:
        existing = session_store.get(payload.session_id)
        if existing:
            if payload.user_id:
                existing.user_id = payload.user_id
            return existing
        # allow clients to keep their own id across restarts
        session = Session(id=payload.session_id, user_id=user_id)
        if payload.language:
            session.language = normalize_language(payload.language)
        with session_store._lock:  # noqa: SLF001 - single-process demo store
            session_store._sessions[session.id] = session
        return session
    return session_store.create(user_id, normalize_language(payload.language or settings.default_language))


def resolve_session_offer(session: Session, provider: FoodProvider) -> Offer | None:
    """Return the validated offer attached to a session cart, clearing stale codes."""
    if not session.cart or not session.offer_code:
        return None
    offer = get_offer(session.offer_code)
    if offer is None:
        session.offer_code = None
        return None
    restaurant = provider.get_restaurant(session.cart[0].restaurant_id)
    error = validate_offer(offer, session.cart, restaurant)
    if error:
        session.offer_code = None
        return None
    return offer


def build_cart(session: Session, provider: FoodProvider) -> Cart:
    offer = resolve_session_offer(session, provider)
    bill = compute_bill(session.cart, offer)
    return Cart(
        session_id=session.id,
        lines=session.cart,
        bill=bill,
        offer=offer,
        item_count=sum(line.quantity for line in session.cart),
        restaurant_id=session.cart[0].restaurant_id if session.cart else None,
        restaurant_name=session.cart[0].restaurant_name if session.cart else None,
    )


def location_payload(session: Session, user: User | None) -> dict:
    """Describe the active browsing/delivery location for a session."""
    addresses = user.addresses if user else []
    address = next((a for a in addresses if a.id == session.address_id), None)
    if address is not None:
        return {
            "address_id": address.id,
            "city": address.city,
            "area": address.area,
            "label": f"{address.area}, {address.city}",
            "address": address.model_dump(mode="json"),
        }
    city = session.city or (addresses[0].city if addresses else "Bengaluru")
    area = session.area or (addresses[0].area if addresses else "")
    return {
        "address_id": None,
        "city": city,
        "area": area,
        "label": f"{area}, {city}" if area else city,
        "address": None,
    }


def initialise_session_location(session: Session, user: User | None) -> None:
    addresses = user.addresses if user else []
    default = next((a for a in addresses if a.is_default), addresses[0] if addresses else None)
    if default is not None:
        session.address_id = default.id
        session.city = default.city
        session.area = default.area
    elif session.city is None:
        session.city = "Bengaluru"

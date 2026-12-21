"""Session helpers shared by REST, WebSocket and the voice service."""

from __future__ import annotations

from ..config import get_settings
from ..dialogue.session import Session, session_store
from ..i18n import normalize_language
from ..pricing import compute_bill
from ..providers.base import FoodProvider
from ..schemas import Cart, TurnRequest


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


def build_cart(session: Session, provider: FoodProvider) -> Cart:
    bill = compute_bill(session.cart)
    return Cart(
        session_id=session.id,
        lines=session.cart,
        bill=bill,
        item_count=sum(line.quantity for line in session.cart),
        restaurant_id=session.cart[0].restaurant_id if session.cart else None,
        restaurant_name=session.cart[0].restaurant_name if session.cart else None,
    )

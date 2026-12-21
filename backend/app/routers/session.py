"""POST /api/session - start a voice session and greet the user."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from .. import deps
from ..config import get_settings
from ..dialogue.session import session_store
from ..i18n import normalize_language
from ..schemas import Cart, Language, Address, User
from ..services.session_service import build_cart, initialise_session_location, location_payload
from ..voice import tts

router = APIRouter(prefix="/api", tags=["session"])


class SessionStartRequest(BaseModel):
    language: Language | None = None
    user_id: str | None = None


class LocationInfo(BaseModel):
    address_id: str | None = None
    city: str = "Bengaluru"
    area: str = ""
    label: str = "Bengaluru"
    address: Address | None = None


class SessionStartResponse(BaseModel):
    session_id: str
    language: Language
    user: User
    addresses: list[Address]
    location: LocationInfo
    cart: Cart
    greeting: str
    ask: str | None = None
    audio_base64: str | None = None
    audio_mime: str | None = None


@router.post("/session", response_model=SessionStartResponse)
def start_session(request: SessionStartRequest | None = None) -> SessionStartResponse:
    request = request or SessionStartRequest()
    settings = get_settings()
    user_id = request.user_id or settings.demo_user_id
    language = normalize_language(request.language or settings.default_language)
    session = session_store.create(user_id, language)
    user = deps.provider.get_user(user_id)
    initialise_session_location(session, user)
    greeting = deps.manager.greeting(session, user)
    speech = tts.synthesize(greeting.reply, language)
    return SessionStartResponse(
        session_id=session.id,
        language=language,  # type: ignore[arg-type]
        user=user or User(id=user_id, name="Guest"),
        addresses=user.addresses if user else [],
        location=LocationInfo(**location_payload(session, user)),
        cart=build_cart(session, deps.provider),
        greeting=greeting.reply,
        ask=greeting.ask,
        audio_base64=speech.audio_base64,
        audio_mime=speech.mime if speech.has_audio else None,
    )


@router.get("/session/{session_id}")
def get_session(session_id: str) -> dict:
    session = session_store.get(session_id)
    if not session:
        return {"found": False}
    user = deps.provider.get_user(session.user_id)
    return {
        "found": True,
        "session_id": session.id,
        "language": session.language,
        "stage": session.stage,
        "last_order_id": session.last_order_id,
        "cart": build_cart(session, deps.provider).model_dump(mode="json"),
        "addresses": [a.model_dump(mode="json") for a in (user.addresses if user else [])],
        "location": location_payload(session, user),
    }

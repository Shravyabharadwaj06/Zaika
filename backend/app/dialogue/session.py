"""In-memory voice session state (one per browser tab / WebSocket)."""

from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from ..schemas import CartLine, SearchOption


@dataclass
class Session:
    id: str
    user_id: str
    language: str = "en"
    stage: str = "idle"
    cart: list[CartLine] = field(default_factory=list)
    query: dict = field(default_factory=dict)
    options: list[SearchOption] = field(default_factory=list)
    selected: SearchOption | None = None
    quantity: int = 1
    payment_mode: str | None = None
    address_id: str | None = None
    address_confirmed: bool = False
    offer_code: str | None = None
    city: str | None = None
    area: str | None = None
    last_question: str | None = None
    last_order_id: str | None = None
    last_intent: str = "unknown"
    turn_count: int = 0
    over_budget_ack: bool = False
    detected_language: str = "en"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    history: list[dict] = field(default_factory=list)

    @property
    def restaurant_id(self) -> str | None:
        return self.cart[0].restaurant_id if self.cart else None

    def reset_flow(self) -> None:
        self.stage = "idle"
        self.cart = []
        self.query = {}
        self.options = []
        self.selected = None
        self.quantity = 1
        self.payment_mode = None
        self.address_confirmed = False
        self.address_id = None
        self.offer_code = None
        self.last_question = None
        self.over_budget_ack = False

    def remember(self, role: str, text: str) -> None:
        self.history.append({"role": role, "text": text, "at": datetime.now(timezone.utc).isoformat()})
        self.history = self.history[-20:]


class SessionStore:
    def __init__(self) -> None:
        self._sessions: dict[str, Session] = {}
        self._lock = threading.Lock()

    def create(self, user_id: str, language: str = "en") -> Session:
        session = Session(id="sess-" + uuid.uuid4().hex[:12], user_id=user_id, language=language)
        with self._lock:
            self._sessions[session.id] = session
        return session

    def get(self, session_id: str) -> Session | None:
        with self._lock:
            return self._sessions.get(session_id)

    def get_or_create(self, session_id: str | None, user_id: str, language: str = "en") -> Session:
        if session_id:
            existing = self.get(session_id)
            if existing:
                return existing
        return self.create(user_id, language)

    def drop(self, session_id: str) -> None:
        with self._lock:
            self._sessions.pop(session_id, None)

    def all(self) -> list[Session]:
        with self._lock:
            return list(self._sessions.values())


session_store = SessionStore()

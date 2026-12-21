"""Pydantic schemas shared by the API layer, dialogue manager and providers."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

Language = Literal["en", "hi", "kn", "ta", "te", "mixed"]
Intent = Literal[
    "search_food",
    "refine_search",
    "select_option",
    "set_quantity",
    "confirm_order",
    "choose_payment",
    "confirm_address",
    "track_order",
    "cancel",
    "repeat_last_order",
    "unknown",
]

FALLBACK_INTENTS: tuple[str, ...] = (
    "search_food",
    "refine_search",
    "select_option",
    "set_quantity",
    "confirm_order",
    "choose_payment",
    "confirm_address",
    "track_order",
    "cancel",
    "repeat_last_order",
    "unknown",
)


# ---------------------------------------------------------------- model contract
class ConversationState(BaseModel):
    current_dish: str | None = None
    budget: float | None = None
    cart: Any = None
    last_question: str | None = None


class PredictRequest(BaseModel):
    text: str
    language_hint: Language | None = None
    state: ConversationState = Field(default_factory=ConversationState)


class Slots(BaseModel):
    dish: str | None = None
    quantity: int | None = None
    budget: float | None = None
    cuisine: str | None = None
    diet: Literal["veg", "non-veg"] | None = None
    restaurant: str | None = None
    payment_mode: Literal["upi", "cod"] | None = None
    language: Language | None = None


class PredictResponse(BaseModel):
    intent: Intent
    slots: Slots
    confidence: float = Field(ge=0, le=1)
    language: Language
    source: Literal["model", "stub", "stub_fallback"] = "model"


# ---------------------------------------------------------------------- catalogue
class Restaurant(BaseModel):
    id: str
    name: str
    area: str
    city: str = "Bengaluru"
    cuisines: list[str] = Field(default_factory=list)
    rating: float = 0
    rating_count: int = 0
    delivery_time_min: int = 30
    cost_for_two: int = 300
    veg_only: bool = False
    tags: list[str] = Field(default_factory=list)
    image: str | None = None


class MenuItem(BaseModel):
    id: str
    restaurant_id: str
    name: str
    description: str = ""
    price: float
    category: str = "Main"
    veg: bool = True
    spicy: bool = False
    tags: list[str] = Field(default_factory=list)
    in_stock: bool = True


class RestaurantWithMenu(Restaurant):
    menu: list[MenuItem] = Field(default_factory=list)


class Address(BaseModel):
    id: str
    label: str = "Home"
    line1: str
    line2: str = ""
    area: str = ""
    city: str = "Bengaluru"
    pincode: str = ""
    is_default: bool = False

    @property
    def one_line(self) -> str:
        parts = [self.line1, self.line2, self.area, self.city, self.pincode]
        return ", ".join(p for p in parts if p)


class User(BaseModel):
    id: str
    name: str
    phone: str = ""
    preferred_language: Language = "en"
    addresses: list[Address] = Field(default_factory=list)


# ----------------------------------------------------------------------- pricing
class BillLine(BaseModel):
    key: str
    label: str
    amount: float


class Bill(BaseModel):
    lines: list[BillLine] = Field(default_factory=list)
    subtotal: float = 0
    discount: float = 0
    offer_code: str | None = None
    offer_title: str | None = None
    packaging: float = 0
    delivery: float = 0
    platform: float = 0
    gst: float = 0
    total: float = 0
    free_delivery: bool = False
    currency: str = "INR"


# ------------------------------------------------------------------------- offers
class Offer(BaseModel):
    code: str
    title: str
    subtitle: str = ""
    description: str = ""
    discount_type: Literal["flat", "percent"] = "flat"
    value: float
    min_order: float = 0
    max_discount: float | None = None
    cities: list[str] = Field(default_factory=list)
    cuisines: list[str] = Field(default_factory=list)
    restaurant_ids: list[str] = Field(default_factory=list)
    terms: str = ""
    badge: str = ""
    accent: str = "orange"


# -------------------------------------------------------------------------- cart
class CartLine(BaseModel):
    item_id: str
    name: str
    restaurant_id: str
    restaurant_name: str = ""
    price: float
    quantity: int = 1
    veg: bool = True

    @property
    def line_total(self) -> float:
        return round(self.price * self.quantity, 2)


class Cart(BaseModel):
    session_id: str
    lines: list[CartLine] = Field(default_factory=list)
    bill: Bill = Field(default_factory=Bill)
    offer: Offer | None = None
    item_count: int = 0
    restaurant_id: str | None = None
    restaurant_name: str | None = None

    @property
    def is_empty(self) -> bool:
        return not self.lines


# ------------------------------------------------------------------- search result
class SearchOption(BaseModel):
    item: MenuItem
    restaurant: Restaurant
    score: float = 0

    @property
    def label(self) -> str:
        return f"{self.item.name} - Rs {int(self.item.price)} ({self.restaurant.name})"


# ------------------------------------------------------------------------ orders
class OrderStatus(BaseModel):
    code: Literal["placed", "confirmed", "preparing", "out_for_delivery", "delivered", "cancelled"]
    label: str
    at: str | None = None


class Order(BaseModel):
    id: str
    session_id: str
    user_id: str
    restaurant_id: str
    restaurant_name: str
    items: list[CartLine]
    bill: Bill
    payment_mode: Literal["upi", "cod"]
    address: Address
    status: str = "confirmed"
    placed_at: str
    eta_minutes: int = 30
    tracking: list[OrderStatus] = Field(default_factory=list)


# ------------------------------------------------------------------- turn payload
class TurnRequest(BaseModel):
    session_id: str | None = None
    text: str | None = None
    audio_base64: str | None = None
    audio_mime: str = "audio/webm"
    language: Language | None = None
    user_id: str | None = None


class UIEvent(BaseModel):
    type: str
    payload: dict[str, Any] = Field(default_factory=dict)


class TurnResponse(BaseModel):
    session_id: str
    transcript: str = ""
    reply: str = ""
    language: Language = "en"
    intent: Intent = "unknown"
    confidence: float = 0
    slots: Slots = Field(default_factory=Slots)
    nlu_source: str = "stub"
    stage: str = "idle"
    ask: str | None = None
    options: list[SearchOption] = Field(default_factory=list)
    cart: Cart | None = None
    bill: Bill | None = None
    order: Order | None = None
    events: list[UIEvent] = Field(default_factory=list)
    needs_text_input: bool = False
    audio_base64: str | None = None
    audio_mime: str | None = None
    latency_ms: int = 0


class SessionResponse(BaseModel):
    session_id: str
    language: Language = "en"
    user: User
    addresses: list[Address] = Field(default_factory=list)
    cart: Cart | None = None
    last_order_id: str | None = None

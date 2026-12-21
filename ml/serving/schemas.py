from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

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


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ConversationState(ContractModel):
    current_dish: str | None = None
    budget: float | None = None
    cart: Any = None
    last_question: str | None = None


class PredictRequest(ContractModel):
    text: str
    language_hint: Language | None = None
    state: ConversationState = Field(default_factory=ConversationState)


class Slots(ContractModel):
    dish: str | None = None
    quantity: int | None = None
    budget: float | None = None
    cuisine: str | None = None
    diet: Literal["veg", "non-veg"] | None = None
    restaurant: str | None = None
    payment_mode: Literal["upi", "cod"] | None = None
    language: Language | None = None


class PredictResponse(ContractModel):
    intent: Intent
    slots: Slots
    confidence: float = Field(ge=0, le=1)
    language: Language

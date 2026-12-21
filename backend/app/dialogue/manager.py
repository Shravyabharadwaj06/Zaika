"""Dialogue manager: the state machine that turns NLU output into actions.

Rules implemented here (from the playbook):
- one question at a time
- always confirm quantity, total and address before placing an order
- read out the full price including every charge
- accept corrections ("no, the cheaper one")
- let the user switch language mid-conversation
- never place an order without a clear yes
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field

from ..config import get_settings
from ..i18n import join, money, normalize_language, t
from ..pricing import bill_to_speech
from ..providers.base import FoodProvider, FoodProviderError
from ..services.session_service import build_cart
from ..schemas import (
    Address,
    Cart,
    CartLine,
    Order,
    PredictResponse,
    SearchOption,
    Slots,
    UIEvent,
    User,
)
from .session import Session

logger = logging.getLogger(__name__)

MAX_QUANTITY = 20
CHEAPER_HINTS = ("cheaper", "cheap", "cheapest", "sasta", "sasti", "saste", "कम", "सस्ता", "ಕಡಿಮೆ", "cheap one")
LANGUAGE_SWITCH_HINTS = {
    "kannada": "kn",
    "ಕನ್ನಡ": "kn",
    "hindi": "hi",
    "हिंदी": "hi",
    "हिन्दी": "hi",
    "english": "en",
    "अंग्रेज़ी": "en",
    "ಇಂಗ್ಲಿಷ್": "en",
}


@dataclass
class TurnResult:
    reply: str
    language: str = "en"
    stage: str = "idle"
    ask: str | None = None
    options: list[SearchOption] = field(default_factory=list)
    cart: Cart | None = None
    bill: object | None = None
    order: Order | None = None
    events: list[UIEvent] = field(default_factory=list)
    needs_text_input: bool = False
    intent: str = "unknown"
    confidence: float = 0.0
    nlu_source: str = "stub"
    nlu_slots: Slots = field(default_factory=Slots)


class DialogueManager:
    def __init__(self, provider: FoodProvider) -> None:
        self.provider = provider

    # ------------------------------------------------------------------ utilities
    def _user(self, session: Session) -> User | None:
        return self.provider.get_user(session.user_id)

    def _address(self, session: Session) -> Address | None:
        user = self._user(session)
        if not user or not user.addresses:
            return None
        if session.address_id:
            for address in user.addresses:
                if address.id == session.address_id:
                    if session.city and address.city.lower() != session.city.lower():
                        session.address_id = None
                        break
                    session.city = address.city
                    session.area = address.area
                    return address
        candidates = [
            address
            for address in user.addresses
            if not session.city or address.city.lower() == session.city.lower()
        ]
        if not candidates:
            return None
        chosen = next((address for address in candidates if address.is_default), candidates[0])
        session.address_id = chosen.id
        session.city = chosen.city
        session.area = chosen.area
        return chosen

    def _cart(self, session: Session) -> Cart:
        return build_cart(session, self.provider)

    def _cart_event(self, session: Session) -> UIEvent:
        return UIEvent(type="cart", payload={"cart": self._cart(session).model_dump(mode="json")})

    def _options_event(self, options: list[SearchOption]) -> UIEvent:
        return UIEvent(
            type="options",
            payload={"options": [option.model_dump(mode="json") for option in options]},
        )

    def _items_phrase(self, session: Session, language: str) -> str:
        return join([f"{line.quantity} x {line.name}" for line in session.cart], language)

    def _options_phrase(self, options: list[SearchOption], language: str) -> str:
        parts = [
            f"{option.item.name} {money(option.item.price)}"
            + ("" if len({o.restaurant.id for o in options}) == 1 else f" ({option.restaurant.name})")
            for option in options
        ]
        return join(parts, language)

    def _address_phrase(self, address: Address | None) -> str:
        if not address:
            return ""
        return f"{address.label}: {address.line1}, {address.area}"

    @staticmethod
    def _quantity_from_text(text: str) -> int | None:
        numbers = re.findall(r"\b(\d{1,2})\b", text)
        for raw in numbers:
            value = int(raw)
            if 1 <= value <= MAX_QUANTITY:
                return value
        words = {
            "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
            "ek": 1, "do": 2, "teen": 3, "char": 4, "paanch": 5,
            "ondu": 1, "eradu": 2, "mooru": 3, "nalku": 4, "aidu": 5,
            "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5,
            "ಒಂದು": 1, "ಎರಡು": 2, "ಮೂರು": 3, "ನಾಲ್ಕು": 4, "ಐದು": 5,
        }
        for word, value in words.items():
            if word in text.lower():
                return value
        return None

    @staticmethod
    def _ordinal_from_text(text: str) -> int | None:
        lowered = text.lower()
        digits = re.search(r"\b([1-5])\b(?!\s*(?:plates?|pcs|pieces|nos))", lowered)
        if digits:
            return int(digits.group(1))
        table = {
            "first": 1, "pehla": 1, "pehli": 1, "modalu": 1, "पहला": 1, "ಮೊದಲನೇ": 1, "ಮೊದಲ": 1,
            "second": 2, "doosra": 2, "dusra": 2, "eradu": 2, "दूसरा": 2, "ಎರಡನೇ": 2,
            "third": 3, "teesra": 3, "mooru": 3, "तीसरा": 3, "ಮೂರನೇ": 3,
            "last": -1, "aakhri": -1, "ಕೊನೆಯ": -1, "ಕೊನೆಯ": -1,
        }
        for word, value in table.items():
            if word in lowered:
                return value
        return None

    @staticmethod
    def _cheaper_requested(text: str) -> bool:
        return any(hint in text.lower() for hint in CHEAPER_HINTS)

    def _resolve_choice(self, session: Session, text: str) -> SearchOption | None:
        if not session.options:
            return None
        lowered = text.lower()
        # 1) explicit item name
        for option in session.options:
            name = option.item.name.lower()
            stem = name.split("(")[0].strip()
            if stem and stem in lowered:
                return option
        # 2) ordinal ("the second one", "2")
        index = self._ordinal_from_text(text)
        if index:
            if index == -1:
                return session.options[-1]
            if 1 <= index <= len(session.options):
                return session.options[index - 1]
        # 3) "the cheaper one"
        if self._cheaper_requested(text):
            return min(session.options, key=lambda option: option.item.price)
        # 4) default to the first option when the user just says yes
        return None

    # ------------------------------------------------------------------- main entry
    def handle(self, session: Session, nlu: PredictResponse, raw_text: str) -> TurnResult:
        settings = get_settings()
        slots = nlu.slots

        # mid-conversation language switch (either detected or explicitly requested)
        requested = self._language_request(raw_text)
        language = normalize_language(requested or slots.language or session.language)
        session.language = language
        session.detected_language = nlu.language
        session.turn_count += 1

        if requested:
            return TurnResult(
                reply=t("language_switched", language),
                language=language,
                stage=session.stage,
                ask=session.last_question,
                options=session.options,
                cart=self._cart(session),
                bill=self._cart(session).bill,
                intent="unknown",
                confidence=nlu.confidence,
                nlu_source=nlu.source,
                nlu_slots=slots,
                events=[UIEvent(type="language", payload={"language": language})],
            )

        low_confidence = nlu.confidence < settings.nlu_min_confidence
        intent = nlu.intent

        if low_confidence and intent not in {"unknown", "cancel"}:
            logger.info("Low confidence %.2f for '%s' (intent=%s)", nlu.confidence, raw_text, intent)
            return self._reask(session, language, nlu, clarify=True)

        handlers = {
            "search_food": self._search,
            "refine_search": self._refine,
            "select_option": self._select,
            "set_quantity": self._set_quantity,
            "choose_payment": self._choose_payment,
            "confirm_address": self._confirm_address,
            "confirm_order": self._confirm_order,
            "track_order": self._track,
            "cancel": self._cancel,
            "repeat_last_order": self._repeat_last,
        }
        handler = handlers.get(intent)
        if handler is None:
            return self._reask(session, language, nlu, clarify=True)
        return handler(session, slots, raw_text, language, nlu)

    def _language_request(self, text: str) -> str | None:
        lowered = text.lower()
        for word, code in LANGUAGE_SWITCH_HINTS.items():
            if word in lowered and len(lowered.split()) <= 6:
                return code
        return None

    # ------------------------------------------------------------------- fallbacks
    def _reask(self, session: Session, language: str, nlu: PredictResponse, clarify: bool = False) -> TurnResult:
        question = self._question_for_stage(session, language)
        reply = t("clarify", language)
        if question:
            reply = f"{reply} {question}"
        return TurnResult(
            reply=reply,
            language=language,
            stage=session.stage,
            ask=session.last_question,
            options=session.options,
            cart=self._cart(session),
            bill=self._cart(session).bill,
            needs_text_input=False,
            intent=nlu.intent,
            confidence=nlu.confidence,
            nlu_source=nlu.source,
            nlu_slots=nlu.slots,
            events=[UIEvent(type="low_confidence", payload={"confidence": nlu.confidence})],
        )

    def _question_for_stage(self, session: Session, language: str) -> str | None:
        if not session.cart:
            return None
        address = self._address(session)
        if session.last_question == "payment":
            return t("ask_payment", language)
        if session.last_question == "confirm_address":
            return t("ask_address", language, address=self._address_phrase(address))
        if session.last_question == "confirm_order":
            return t("await_confirmation", language)
        return None

    # ---------------------------------------------------------------------- search
    def _search(self, session: Session, slots: Slots, text: str, language: str, nlu: PredictResponse) -> TurnResult:
        if slots.dish:
            session.query["dish"] = slots.dish
        if slots.budget:
            session.query["budget"] = slots.budget
        if slots.diet:
            session.query["diet"] = slots.diet
        if slots.cuisine:
            session.query["cuisine"] = slots.cuisine
        if slots.restaurant:
            session.query["restaurant"] = slots.restaurant
        return self._run_search(session, language, nlu, reset_budget=False)

    def _run_search(
        self,
        session: Session,
        language: str,
        nlu: PredictResponse,
        reset_budget: bool,
        intent: str = "search_food",
    ) -> TurnResult:
        query = session.query
        budget = None if reset_budget else query.get("budget")
        dish = query.get("dish")
        options = self.provider.search_items(
            query=dish,
            budget=budget,
            diet=query.get("diet"),
            cuisine=query.get("cuisine"),
            restaurant_id=query.get("restaurant"),
            limit=3,
            city=session.city,
        )
        session.options = options
        session.stage = "options"
        session.last_question = "select_option"

        if not options:
            session.stage = "idle"
            session.last_question = None
            if dish:
                reply = t("no_results", language, dish=dish, budget=int(query.get("budget") or 0))
            else:
                reply = t("no_results_dish", language)
            return TurnResult(
                reply=reply,
                language=language,
                stage="idle",
                ask=None,
                cart=self._cart(session),
                bill=self._cart(session).bill,
                intent=intent,
                confidence=nlu.confidence,
                nlu_source=nlu.source,
                nlu_slots=nlu.slots,
                events=[UIEvent(type="no_results", payload={"query": query})],
            )

        phrase = self._options_phrase(options, language)
        if reset_budget:
            reply = t("budget_raised", language, list=phrase)
        elif budget:
            reply = t("options_found_budget", language, count=len(options), list=phrase, budget=money(budget))
        else:
            reply = t("options_found", language, count=len(options), list=phrase)

        return TurnResult(
            reply=reply,
            language=language,
            stage="options",
            ask="select_option",
            options=options,
            cart=self._cart(session),
            bill=self._cart(session).bill,
            intent=intent,
            confidence=nlu.confidence,
            nlu_source=nlu.source,
            nlu_slots=nlu.slots,
            events=[
                self._options_event(options),
                UIEvent(type="highlight", payload={"target": "options"}),
            ],
        )

    def _refine(self, session: Session, slots: Slots, text: str, language: str, nlu: PredictResponse) -> TurnResult:
        lowered = text.lower().strip(" .!?")
        plain_no = lowered in {"no", "nope", "nahi", "nahin", "na", "नहीं", "ना", "इल्ल", "ಬೇಡ", "not now"}
        if plain_no and not (
            slots.budget or slots.diet or slots.cuisine or (slots.dish and slots.dish in lowered)
        ):
            return TurnResult(
                reply=t("what_to_change", language),
                language=language,
                stage=session.stage,
                ask=session.last_question,
                options=session.options,
                cart=self._cart(session),
                bill=self._cart(session).bill,
                intent="refine_search",
                confidence=nlu.confidence,
                nlu_source=nlu.source,
                nlu_slots=slots,
            )
        if slots.budget:
            session.query["budget"] = slots.budget
        if slots.diet:
            session.query["diet"] = slots.diet
        if slots.cuisine:
            session.query["cuisine"] = slots.cuisine
        if slots.dish:
            session.query["dish"] = slots.dish

        # "no, the cheaper one" applied to the visible options
        if self._cheaper_requested(text) and session.options:
            cheapest = min(session.options, key=lambda option: option.item.price)
            session.selected = cheapest
            session.quantity = slots.quantity or 1
            if slots.quantity:
                return self._add_to_cart(session, language, nlu, quantity=slots.quantity)
            session.stage = "quantity"
            session.last_question = "quantity"
            return TurnResult(
                reply=t("ask_quantity", language, item=cheapest.item.name, price=money(cheapest.item.price)),
                language=language,
                stage="quantity",
                ask="quantity",
                options=session.options,
                cart=self._cart(session),
                bill=self._cart(session).bill,
                intent="refine_search",
                confidence=nlu.confidence,
                nlu_source=nlu.source,
                nlu_slots=slots,
                events=[
                    UIEvent(type="select", payload={"item_id": cheapest.item.id, "restaurant_id": cheapest.restaurant.id}),
                    UIEvent(type="highlight", payload={"target": "options", "item_id": cheapest.item.id}),
                ],
            )

        if not session.query.get("dish") and not session.query.get("cuisine") and not session.query.get("diet"):
            return self._reask(session, language, nlu, clarify=True)

        result = self._run_search(session, language, nlu, reset_budget=False, intent=nlu.intent)
        if result.stage == "options":
            phrase = self._options_phrase(result.options, language)
            result.reply = t("refine_applied", language, list=phrase)
        return result

    # -------------------------------------------------------------------- selecting
    def _select(self, session: Session, slots: Slots, text: str, language: str, nlu: PredictResponse) -> TurnResult:
        if not session.options:
            return self._reask(session, language, nlu, clarify=True)
        choice = self._resolve_choice(session, text)
        if choice is None and slots.quantity and session.options:
            # e.g. "2 plates" straight after the options: first option, stated quantity
            choice = session.options[0]
        if choice is None:
            return self._reask(session, language, nlu, clarify=True)
        session.selected = choice
        if slots.quantity:
            return self._add_to_cart(session, language, nlu, quantity=slots.quantity)
        session.stage = "quantity"
        session.last_question = "quantity"
        return TurnResult(
            reply=t("ask_quantity", language, item=choice.item.name, price=money(choice.item.price)),
            language=language,
            stage="quantity",
            ask="quantity",
            options=session.options,
            cart=self._cart(session),
            bill=self._cart(session).bill,
            intent="select_option",
            confidence=nlu.confidence,
            nlu_source=nlu.source,
            nlu_slots=slots,
            events=[
                UIEvent(type="select", payload={"item_id": choice.item.id, "restaurant_id": choice.restaurant.id}),
                UIEvent(
                    type="navigate",
                    payload={"page": "restaurant", "restaurant_id": choice.restaurant.id, "item_id": choice.item.id},
                ),
            ],
        )

    # --------------------------------------------------------------------- quantity
    def _set_quantity(self, session: Session, slots: Slots, text: str, language: str, nlu: PredictResponse) -> TurnResult:
        quantity = slots.quantity or self._quantity_from_text(text)
        if not quantity:
            if session.selected:
                return TurnResult(
                    reply=t("ask_quantity_followup", language, item=session.selected.item.name),
                    language=language,
                    stage="quantity",
                    ask="quantity",
                    options=session.options,
                    cart=self._cart(session),
                    bill=self._cart(session).bill,
                    intent="set_quantity",
                    confidence=nlu.confidence,
                    nlu_source=nlu.source,
                    nlu_slots=slots,
                )
            return self._reask(session, language, nlu, clarify=True)
        if not session.selected and not session.cart:
            return self._reask(session, language, nlu, clarify=True)
        return self._add_to_cart(session, language, nlu, quantity=quantity)

    def _add_to_cart(self, session: Session, language: str, nlu: PredictResponse, quantity: int) -> TurnResult:
        quantity = max(1, min(quantity, MAX_QUANTITY))
        selected = session.selected
        if selected is None:
            if not session.cart:
                return self._reask(session, language, nlu, clarify=True)
            session.cart[-1].quantity = quantity
            notes = ""
        else:
            notes = ""
            # single-restaurant demo rule: switching restaurant resets the cart
            if session.cart and session.cart[0].restaurant_id != selected.item.restaurant_id:
                session.cart = []
                session.offer_code = None
                notes = t("new_restaurant_note", language) + " "
            line = next((line for line in session.cart if line.item_id == selected.item.id), None)
            if line:
                line.quantity = quantity
            else:
                session.cart.append(
                    CartLine(
                        item_id=selected.item.id,
                        name=selected.item.name,
                        restaurant_id=selected.item.restaurant_id,
                        restaurant_name=selected.restaurant.name,
                        price=selected.item.price,
                        quantity=quantity,
                        veg=selected.item.veg,
                    )
                )
            session.selected = None
            session.options = []

        cart = self._cart(session)
        session.quantity = quantity
        session.stage = "payment"
        session.last_question = "payment"
        session.over_budget_ack = False

        item_name = cart.lines[-1].name
        reply = (
            f"{notes}"
            + t("quantity_set", language, quantity=quantity, item=item_name, total=money(cart.bill.total))
            + " "
            + t("ask_payment", language)
        )
        return TurnResult(
            reply=reply,
            language=language,
            stage="payment",
            ask="payment",
            cart=cart,
            bill=cart.bill,
            intent=nlu.intent,
            confidence=nlu.confidence,
            nlu_source=nlu.source,
            nlu_slots=nlu.slots,
            events=[
                self._cart_event(session),
                UIEvent(type="highlight", payload={"target": "bill"}),
            ],
        )

    # ---------------------------------------------------------------------- payment
    def _choose_payment(self, session: Session, slots: Slots, text: str, language: str, nlu: PredictResponse) -> TurnResult:
        if not session.cart:
            return TurnResult(
                reply=t("nothing_in_cart", language),
                language=language,
                stage="idle",
                cart=self._cart(session),
                bill=self._cart(session).bill,
                intent="choose_payment",
                confidence=nlu.confidence,
                nlu_source=nlu.source,
                nlu_slots=slots,
            )
        mode = slots.payment_mode
        if not mode:
            lowered = text.lower()
            if any(word in lowered for word in ("upi", "gpay", "paytm", "phonepe", "online", "यूपीआई", "ಯುಪಿಐ")):
                mode = "upi"
            elif any(word in lowered for word in ("cash", "cod", "कैश", "ನಗದು")):
                mode = "cod"
        if not mode:
            return TurnResult(
                reply=t("ask_payment", language),
                language=language,
                stage="payment",
                ask="payment",
                cart=self._cart(session),
                bill=self._cart(session).bill,
                intent="choose_payment",
                confidence=nlu.confidence,
                nlu_source=nlu.source,
                nlu_slots=slots,
            )
        session.payment_mode = mode
        address = self._address(session)
        session.stage = "address"
        session.last_question = "confirm_address"
        mode_label = t("payment_upi" if mode == "upi" else "payment_cod", language)
        return TurnResult(
            reply=t("payment_set", language, mode=mode_label, address=self._address_phrase(address)),
            language=language,
            stage="address",
            ask="confirm_address",
            cart=self._cart(session),
            bill=self._cart(session).bill,
            intent="choose_payment",
            confidence=nlu.confidence,
            nlu_source=nlu.source,
            nlu_slots=slots,
            events=[
                UIEvent(type="payment", payload={"payment_mode": mode}),
                UIEvent(type="address", payload={"address": address.model_dump(mode="json") if address else None}),
                self._cart_event(session),
            ],
        )

    # ---------------------------------------------------------------------- address
    def _confirm_address(self, session: Session, slots: Slots, text: str, language: str, nlu: PredictResponse) -> TurnResult:
        if not session.cart:
            return TurnResult(
                reply=t("nothing_in_cart", language),
                language=language,
                stage="idle",
                cart=self._cart(session),
                bill=self._cart(session).bill,
                intent="confirm_address",
                confidence=nlu.confidence,
                nlu_source=nlu.source,
                nlu_slots=slots,
            )
        address = self._address(session)
        if not address:
            return self._reask(session, language, nlu, clarify=True)
        if session.last_question == "payment" or not session.payment_mode:
            # address arrives before payment: do not skip the required payment question
            session.stage = "payment"
            session.last_question = "payment"
            return TurnResult(
                reply=t("need_payment_first", language),
                language=language,
                stage="payment",
                ask="payment",
                cart=self._cart(session),
                bill=self._cart(session).bill,
                intent="confirm_address",
                confidence=nlu.confidence,
                nlu_source=nlu.source,
                nlu_slots=slots,
            )
        session.address_confirmed = True
        session.stage = "confirm"
        session.last_question = "confirm_order"
        bill = self._cart(session).bill
        return TurnResult(
            reply=t("address_confirmed", language, bill=bill_to_speech(bill, language)),
            language=language,
            stage="confirm",
            ask="confirm_order",
            cart=self._cart(session),
            bill=bill,
            intent="confirm_address",
            confidence=nlu.confidence,
            nlu_source=nlu.source,
            nlu_slots=slots,
            events=[
                UIEvent(type="address", payload={"address": address.model_dump(mode="json")}),
                UIEvent(type="highlight", payload={"target": "bill"}),
            ],
        )

    # ---------------------------------------------------------------------- confirm
    def _confirm_order(self, session: Session, slots: Slots, text: str, language: str, nlu: PredictResponse) -> TurnResult:
        if not session.cart:
            # the user agreed to raise the budget after a failed budget search
            if session.last_question == "select_option" and session.options:
                choice = session.options[0]
                session.selected = choice
                return self._add_to_cart(session, language, nlu, quantity=slots.quantity or 1)
            if session.query.get("budget"):
                session.query.pop("budget", None)
                return self._run_search(session, language, nlu, reset_budget=False)
            return TurnResult(
                reply=t("nothing_in_cart", language),
                language=language,
                stage="idle",
                cart=self._cart(session),
                bill=self._cart(session).bill,
                intent="confirm_order",
                confidence=nlu.confidence,
                nlu_source=nlu.source,
                nlu_slots=slots,
            )
        if not session.payment_mode:
            session.stage = "payment"
            session.last_question = "payment"
            return TurnResult(
                reply=t("need_payment_first", language),
                language=language,
                stage="payment",
                ask="payment",
                cart=self._cart(session),
                bill=self._cart(session).bill,
                intent="confirm_order",
                confidence=nlu.confidence,
                nlu_source=nlu.source,
                nlu_slots=slots,
            )
        address = self._address(session)
        if not session.address_confirmed or not address:
            session.stage = "address"
            session.last_question = "confirm_address"
            return TurnResult(
                reply=t("need_address_first", language, address=self._address_phrase(address)),
                language=language,
                stage="address",
                ask="confirm_address",
                cart=self._cart(session),
                bill=self._cart(session).bill,
                intent="confirm_order",
                confidence=nlu.confidence,
                nlu_source=nlu.source,
                nlu_slots=slots,
            )

        cart = self._cart(session)
        budget = session.query.get("budget")
        over_budget = bool(budget) and cart.bill.total > float(budget)
        if over_budget and not session.over_budget_ack:
            session.over_budget_ack = True
            return TurnResult(
                reply=t("over_budget", language, total=money(cart.bill.total), budget=money(float(budget))),
                language=language,
                stage="confirm",
                ask="confirm_order",
                cart=cart,
                bill=cart.bill,
                intent="confirm_order",
                confidence=nlu.confidence,
                nlu_source=nlu.source,
                nlu_slots=slots,
                events=[UIEvent(type="highlight", payload={"target": "bill"})],
            )

        try:
            order = self.provider.place_order(
                session_id=session.id,
                user_id=session.user_id,
                lines=session.cart,
                address=address,
                payment_mode=session.payment_mode,
                offer=cart.offer,
            )
        except FoodProviderError as exc:
            logger.exception("Order placement failed: %s", exc)
            return TurnResult(
                reply=t("order_failed", language),
                language=language,
                stage=session.stage,
                cart=cart,
                bill=cart.bill,
                intent="confirm_order",
                confidence=nlu.confidence,
                nlu_source=nlu.source,
                nlu_slots=slots,
            )

        session.last_order_id = order.id
        session.stage = "placed"
        session.last_question = None
        session.cart = []
        session.offer_code = None
        session.payment_mode = None
        session.address_confirmed = False
        session.over_budget_ack = False
        session.query = {}

        mode_label = t("payment_upi" if order.payment_mode == "upi" else "payment_cod", language)
        return TurnResult(
            reply=t("order_placed", language, order_id=order.id, eta=order.eta_minutes, mode=mode_label),
            language=language,
            stage="placed",
            cart=self._cart(session),
            bill=order.bill,
            order=order,
            intent="confirm_order",
            confidence=nlu.confidence,
            nlu_source=nlu.source,
            nlu_slots=slots,
            events=[
                self._cart_event(session),
                UIEvent(type="order_placed", payload={"order": order.model_dump(mode="json")}),
                UIEvent(type="navigate", payload={"page": "tracking", "order_id": order.id}),
            ],
        )

    # ---------------------------------------------------------------------- tracking
    def _track(self, session: Session, slots: Slots, text: str, language: str, nlu: PredictResponse) -> TurnResult:
        order = None
        if session.last_order_id:
            order = self.provider.track_order(session.last_order_id)
        if order is None:
            latest = self.provider.get_user(session.user_id)
            order = None
            from ..store import order_store  # local import keeps provider coupling low

            order = order_store.latest_order(session.id) or order_store.latest_order_for_user(
                latest.id if latest else session.user_id
            )
        if order is None:
            return TurnResult(
                reply=t("not_tracking", language),
                language=language,
                stage=session.stage,
                cart=self._cart(session),
                bill=self._cart(session).bill,
                intent="track_order",
                confidence=nlu.confidence,
                nlu_source=nlu.source,
                nlu_slots=slots,
            )
        session.last_order_id = order.id
        status_label = t(f"status_{order.status}", language)
        return TurnResult(
            reply=t("tracking", language, order_id=order.id, status=status_label, eta=order.eta_minutes),
            language=language,
            stage="tracking",
            cart=self._cart(session),
            bill=self._cart(session).bill,
            order=order,
            intent="track_order",
            confidence=nlu.confidence,
            nlu_source=nlu.source,
            nlu_slots=slots,
            events=[
                UIEvent(type="tracking", payload={"order": order.model_dump(mode="json")}),
                UIEvent(type="navigate", payload={"page": "tracking", "order_id": order.id}),
            ],
        )

    # ------------------------------------------------------------------------ cancel
    def _cancel(self, session: Session, slots: Slots, text: str, language: str, nlu: PredictResponse) -> TurnResult:
        if session.stage in {"placed", "tracking"} and session.last_order_id:
            return TurnResult(
                reply=t("cancel_confirmed_order", language),
                language=language,
                stage=session.stage,
                cart=self._cart(session),
                bill=self._cart(session).bill,
                intent="cancel",
                confidence=nlu.confidence,
                nlu_source=nlu.source,
                nlu_slots=slots,
            )
        session.reset_flow()
        return TurnResult(
            reply=t("cart_cleared", language),
            language=language,
            stage="idle",
            cart=self._cart(session),
            bill=self._cart(session).bill,
            intent="cancel",
            confidence=nlu.confidence,
            nlu_source=nlu.source,
            nlu_slots=slots,
            events=[self._cart_event(session)],
        )

    # ------------------------------------------------------------------- repeat last
    def _repeat_last(self, session: Session, slots: Slots, text: str, language: str, nlu: PredictResponse) -> TurnResult:
        from ..store import order_store  # local import keeps provider coupling low

        order = order_store.latest_order_for_user(session.user_id)
        if order is None:
            return TurnResult(
                reply=t("no_last_order", language),
                language=language,
                stage="idle",
                cart=self._cart(session),
                bill=self._cart(session).bill,
                intent="repeat_last_order",
                confidence=nlu.confidence,
                nlu_source=nlu.source,
                nlu_slots=slots,
            )
        session.cart = [
            CartLine(
                item_id=line.item_id,
                name=line.name,
                restaurant_id=line.restaurant_id,
                restaurant_name=line.restaurant_name,
                price=line.price,
                quantity=line.quantity,
                veg=line.veg,
            )
            for line in order.items
        ]
        session.address_id = order.address.id
        session.city = order.address.city
        session.area = order.address.area
        session.offer_code = None
        session.address_confirmed = True
        session.payment_mode = order.payment_mode
        session.stage = "confirm"
        session.last_question = "confirm_order"
        cart = self._cart(session)
        mode_label = t("payment_upi" if order.payment_mode == "upi" else "payment_cod", language)
        payment_line = f"{mode_label}." if order.payment_mode else ""
        reply = t(
            "repeat_last",
            language,
            items=self._items_phrase(session, language),
            total=money(cart.bill.total),
            payment_line=payment_line,
        )
        return TurnResult(
            reply=reply,
            language=language,
            stage="confirm",
            ask="confirm_order",
            cart=cart,
            bill=cart.bill,
            intent="repeat_last_order",
            confidence=nlu.confidence,
            nlu_source=nlu.source,
            nlu_slots=slots,
            events=[self._cart_event(session), UIEvent(type="highlight", payload={"target": "bill"})],
        )

    # ---------------------------------------------------------------------- helpers
    def greeting(self, session: Session, user: User | None) -> TurnResult:
        language = normalize_language(session.language)
        name = (user.name if user else "there").split()[0]
        cart = self._cart(session)
        return TurnResult(
            reply=t("greet", language, name=name),
            language=language,
            stage=session.stage,
            ask="search_food",
            cart=cart,
            bill=cart.bill,
            events=[UIEvent(type="greeting", payload={"name": name})],
        )

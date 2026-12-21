"""Rule-based NLU stub.

It returns exactly the same JSON contract as Person B's model
(`intent`, `slots`, `confidence`, `language`) so the product is never blocked by
the model service. It doubles as the runtime fallback when `/predict` is down.

Intentionally simple: keyword and pattern rules, multilingual, no training.
"""

from __future__ import annotations

import re

from ..schemas import ConversationState, PredictRequest, PredictResponse, Slots

NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "a": 1, "an": 1, "single": 1, "double": 2,
    "ek": 1, "do": 2, "teen": 3, "char": 4, "paanch": 5, "panch": 5,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5,
    "ondu": 1, "eradu": 2, "mooru": 3, "nalku": 4, "aidu": 5,
    "ಒಂದು": 1, "ಎರಡು": 2, "ಮೂರು": 3, "ನಾಲ್ಕು": 4, "ಐದು": 5,
}

ORDINALS = {
    "first": 1, "1st": 1, "one": 1, "pehla": 1, "pehli": 1, "modalu": 1, "ondu": 1,
    "second": 2, "2nd": 2, "two": 2, "doosra": 2, "dusra": 2, "eradu": 2,
    "third": 3, "3rd": 3, "three": 3, "teesra": 3, "tisra": 3, "mooru": 3,
    "पहला": 1, "दूसरा": 2, "तीसरा": 3, "ಮೊದಲನೇ": 1, "ಎರಡನೇ": 2, "ಮೂರನೇ": 3,
}

YES_WORDS = {
    "yes", "yeah", "yep", "ok", "okay", "sure", "confirm", "confirmed", "correct", "right",
    "place", "order", "proceed", "done", "haan", "han", "ha", "theek", "thik", "sahi",
    "हाँ", "हां", "ठीक", "सही", "ಹೌದು", "ಸರಿ",
}

NO_WORDS = {
    "no", "nope", "nah", "not", "dont", "don't", "cancel", "stop", "change", "nahi", "nahin",
    "इंकार", "नहीं", "ना", "इल्ल", "ಬೇಡ",
}

CANCEL_PATTERNS = ("cancel", "clear cart", "empty cart", "radd", "start over", "reset",
                   "रद्द", "साफ", "ರದ್ದು", "ಖಾಲಿ")

TRACK_PATTERNS = ("where is my order", "where's my order", "track", "order status", "status of",
                  "kahan", "kaha", "kitni der", "एल्लिदे", "ಎಲ್ಲಿದೆ", "ಟ್ರ್ಯಾಕ್", "ಸ್ಟೇಟಸ್",
                  "ट्रैक", "कहाँ", "कितनी देर")

REPEAT_PATTERNS = ("repeat", "same as last", "last order", "usual", "again", "phir se", "pichla",
                   "ಮತ್ತೆ", "ಕೊನೆಯ", "पिछला", "फिर से", "दोहरा")

PAYMENT_UPI = ("upi", "gpay", "google pay", "phonepe", "paytm", "online", "यूपीआई", "ಯುಪಿಐ")
PAYMENT_COD = ("cash", "cod", "cash on delivery", "pay later", "कैश", "नकद", "ಕ್ಯಾಶ್", "ನಗದು")

ADDRESS_PATTERNS = ("address", "home address", "deliver to", "delivery address", "पता", "ವಿಳಾಸ")

REFINE_WORDS = ("cheaper", "cheap", "cheapest", "budget", "veg only", "vegetarian", "less", "lower",
                "sasta", "sasti", "सस्ता", "ಕಡಿಮೆ", "ಬೇರೆ", "instead", "different", "other")

MEAL_WORDS = (
    "idli", "idly", "dosa", "dose", "vada", "vade", "biryani", "biriyani", "paneer", "thali",
    "meals", "rice", "roti", "naan", "paratha", "poori", "puri", "chaat", "pani puri", "momos",
    "roll", "noodles", "pizza", "cake", "coffee", "juice", "milkshake", "shake", "sambar",
    "bath", "pongal", "upma", "sandwich", "burger", "chicken", "mutton", "fish", "egg",
    "इडली", "डोसा", "वड़ा", "बिरयानी", "पनीर", "थाली", "खाना", "रोटी", "चावल", "चाट",
    "ಇಡ್ಲಿ", "ದೋಸೆ", "ವಡೆ", "ಬಿರಿಯಾನಿ", "ಪನೀರ್", "ಥಾಲಿ", "ಊಟ", "ಅನ್ನ", "ರೊಟ್ಟಿ",
)

CUISINES = ("south indian", "north indian", "udupi", "punjabi", "biryani", "chinese", "italian",
            "pizza", "street food", "seafood", "coastal", "desserts", "bakery", "beverages")

BUDGET_PATTERNS = (
    r"(?:under|below|within|upto|up to|max|budget|andar|के अंदर|तक|ಒಳಗೆ)\s*(?:rs\.?|₹|rupees?|rupaye|rupai|रुपये|ರೂಪಾಯಿ)?\s*(\d{2,5})",
    r"(?:rs\.?|₹)\s*(\d{2,5})",
    r"(\d{2,5})\s*(?:rupees?|rupaye|rupai|rs|रुपये|ರೂಪಾಯಿ|के अंदर|ಒಳಗೆ)",
    r"budget\s*(?:of|is)?\s*(\d{2,5})",
)


def detect_language(text: str, hint: str | None = None) -> str:
    if re.search(r"[\u0C80-\u0CFF]", text):
        return "kn"
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    kw_language: str | None = None
    lowered = text.lower()
    kannada_hints = ("beku", "kodi", "maadi", "eshtu", "ondu", "eradu", "oota", "beda", "heli")
    hindi_hints = ("chahiye", "mujhe", "karo", "kitna", "bhejo", "dedo", "sasta", "paisa", "hai", "haan")
    if any(word in lowered for word in kannada_hints):
        kw_language = "kn"
    elif any(word in lowered for word in hindi_hints):
        kw_language = "hi"
    if kw_language:
        return kw_language
    return hint if hint in {"en", "hi", "kn"} else "en"


def _word_in(text: str, word: str) -> bool:
    """Word match that also works for Indic scripts (combining marks break `\\b`)."""
    if word.isascii():
        return re.search(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])", text) is not None
    return word in text


def _has(text: str, words: tuple[str, ...] | set[str]) -> bool:
    return any(_word_in(text, word) for word in words)


def _extract_quantity(text: str) -> int | None:
    match = re.search(r"\b(\d{1,2})\b", text)
    if match:
        value = int(match.group(1))
        if 1 <= value <= 20:
            return value
    for word, value in NUMBER_WORDS.items():
        if _word_in(text, word):
            return value
    return None


def _extract_budget(text: str) -> float | None:
    for pattern in BUDGET_PATTERNS:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            value = float(match.group(1))
            if 30 <= value <= 5000:
                return value
    return None


def _extract_dish(text: str) -> str | None:
    cleaned = re.sub(
        r"(\d+|under|below|within|upto|up to|rupees?|rs|₹|for|me|please|chahiye|beku|kodi|मुझे|चाहिए|ಕೊಡಿ|ಬೇಕು)",
        " ",
        text,
        flags=re.IGNORECASE,
    )
    words = [w for w in MEAL_WORDS if w in cleaned]
    if not words:
        return None
    words.sort(key=len, reverse=True)
    return words[0]


def _extract_ordinal(text: str) -> int | None:
    match = re.search(r"\b(\d)\b", text)
    if match and 1 <= int(match.group(1)) <= 5:
        return int(match.group(1))
    for word, value in ORDINALS.items():
        if _word_in(text, word):
            return value
    return None


def predict(request: PredictRequest) -> PredictResponse:
    text = request.text.strip()
    lowered = text.lower()
    state: ConversationState = request.state
    language = detect_language(text, request.language_hint)
    slots = Slots(language=language)
    intent = "unknown"
    confidence = 0.35

    quantity = _extract_quantity(lowered)
    budget = _extract_budget(lowered)

    # payment / address / tracking / cancel / repeat are unambiguous keywords
    if (
        _has(lowered, MEAL_WORDS)
        and not _has(lowered, PAYMENT_UPI)
        and not _has(lowered, PAYMENT_COD)
        and not any(p in lowered for p in TRACK_PATTERNS + CANCEL_PATTERNS + REPEAT_PATTERNS)
        and state.last_question not in {"quantity"}
    ):
        # an explicit dish word outranks soft keywords like a bare "yes"
        intent, confidence = "search_food", 0.82
        slots.dish = _extract_dish(lowered)
    elif _has(lowered, PAYMENT_UPI) or _has(lowered, PAYMENT_COD):
        intent = "choose_payment"
        slots.payment_mode = "upi" if _has(lowered, PAYMENT_UPI) else "cod"
        confidence = 0.92
    elif any(p in lowered for p in TRACK_PATTERNS):
        intent, confidence = "track_order", 0.9
    elif any(p in lowered for p in REPEAT_PATTERNS):
        intent, confidence = "repeat_last_order", 0.88
    elif any(p in lowered for p in CANCEL_PATTERNS):
        intent, confidence = "cancel", 0.9
    elif any(p in lowered for p in ADDRESS_PATTERNS) and not quantity:
        intent, confidence = "confirm_address", 0.7
    elif quantity and state.last_question in {"quantity", "confirm_quantity"}:
        intent, confidence = "set_quantity", 0.93
        slots.quantity = quantity
    elif _has(lowered, YES_WORDS) and len(lowered.split()) <= 4:
        intent = "confirm_order"
        confidence = 0.9
        if state.last_question == "confirm_address":
            intent = "confirm_address"
        elif state.last_question == "confirm_order":
            intent = "confirm_order"
    else:
        dish = _extract_dish(lowered)
        ordinal = _extract_ordinal(lowered)
        if dish:
            intent, confidence = "search_food", 0.82
            slots.dish = dish
        elif ordinal and state.last_question in {"select_option", "options"}:
            intent, confidence = "select_option", 0.85
        elif re.search(r"(\d{1,2})\s*(?:plates?|pcs|pieces|nos|प्लेट|ಪ್ಲೇಟ್)", lowered) and state.last_question in {
            "select_option",
            "options",
        }:
            # "2 plates" straight after the options list
            intent, confidence = "select_option", 0.85
        elif state.last_question == "quantity" and quantity:
            intent, confidence = "set_quantity", 0.9
            slots.quantity = quantity
        elif any(word in lowered for word in REFINE_WORDS):
            intent, confidence = "refine_search", 0.75
        elif _has(lowered, YES_WORDS):
            intent, confidence = "confirm_order", 0.8
        elif _has(lowered, NO_WORDS):
            intent, confidence = "refine_search", 0.65

    if budget is not None:
        slots.budget = budget
    if _has(lowered, {"veg", "vegetarian", "शाकाहारी", "ಸಸ್ಯಾಹಾರಿ"}) and "non" not in lowered:
        slots.diet = "veg"
    elif any(word in lowered for word in ("non-veg", "nonveg", "chicken", "mutton", "fish", "egg", "prawn")):
        slots.diet = "non-veg"
    for cuisine in CUISINES:
        if cuisine in lowered:
            if slots.dish and slots.dish in cuisine:
                continue  # "biryani" is a dish here, not a cuisine filter
            slots.cuisine = cuisine
            break
    if intent in {"search_food", "refine_search"} and state.current_dish and not slots.dish:
        slots.dish = state.current_dish
    if slots.quantity is None and quantity and intent in {"search_food", "set_quantity", "confirm_order"}:
        slots.quantity = quantity
    if intent == "select_option":
        # "first one" / "second" carries no quantity; only an explicit "2 plates" does
        explicit = re.search(r"(\d{1,2})\s*(?:plates?|pcs|pieces|nos|प्लेट|ಪ್ಲೇಟ್)", lowered)
        slots.quantity = int(explicit.group(1)) if explicit else None
    if intent in {"refine_search", "search_food"} and not slots.dish and state.current_dish:
        slots.dish = state.current_dish

    return PredictResponse(
        intent=intent,  # type: ignore[arg-type]
        slots=slots,
        confidence=confidence,
        language=language,  # type: ignore[arg-type]
        source="stub",
    )

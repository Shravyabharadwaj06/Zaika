"""Reply templates for the voice assistant (en / hi / kn, English fallback).

Keeping replies short is a latency decision: shorter text synthesises faster.
Every template uses `str.format` placeholders and must stay one or two sentences.
"""

from __future__ import annotations

TEMPLATES: dict[str, dict[str, str]] = {
    # ---------------------------------------------------------------- greetings
    "greet": {
        "en": "Hi {name}! What would you like to order today?",
        "hi": "नमस्ते {name}! आज क्या खाना चाहेंगे?",
        "kn": "ನಮಸ್ಕಾರ {name}! ಇವತ್ತು ಏನು ಆರ್ಡರ್ ಮಾಡಬೇಕು?",
    },
    "greet_back": {
        "en": "Welcome back, {name}. Want to repeat your last order?",
        "hi": "वापस स्वागत है, {name}. पिछला ऑर्डर दोहराएँ?",
        "kn": "ಮತ್ತೆ ಸ್ವಾಗತ, {name}. ಕೊನೆಯ ಆರ್ಡರ್ ಪುನಃ ಮಾಡೋಣವೇ?",
    },
    # ------------------------------------------------------------------- ASR fail
    "asr_empty": {
        "en": "I could not hear that. Please say it again, or type it below.",
        "hi": "मैं सुन नहीं पाया. फिर से बोलिए, या नीचे लिखिए.",
        "kn": "ನನಗೆ ಕೇಳಿಸಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಹೇಳಿ, ಅಥವಾ ಕೆಳಗೆ ಬರೆಯಿರಿ.",
    },
    # ----------------------------------------------------------------- clarifying
    "clarify": {
        "en": "Sorry, I did not catch that. Which dish would you like?",
        "hi": "माफ़ कीजिए, समझ नहीं आया. कौन सा खाना चाहिए?",
        "kn": "ಕ್ಷಮಿಸಿ, ಅರ್ಥವಾಗಲಿಲ್ಲ. ಯಾವ ತಿನಿಸು ಬೇಕು?",
    },
    "clarify_low_confidence": {
        "en": "I am not sure I understood. Did you mean {guess}?",
        "hi": "मुझे पूरा यकीन नहीं. क्या आपका मतलब {guess} था?",
        "kn": "ನನಗೆ ಖಚಿತವಿಲ್ಲ. ನೀವು {guess} ಎಂದು ಹೇಳಿದಿರಾ?",
    },
    "clarify_options": {
        "en": "Should I show you more options or change the budget?",
        "hi": "और विकल्प दिखाऊँ या बजट बदलूँ?",
        "kn": "ಇನ್ನಷ್ಟು ಆಯ್ಕೆ ತೋರಿಸಲೇ ಅಥವಾ ಬಜೆಟ್ ಬದಲಾಯಿಸಲೇ?",
    },
    # --------------------------------------------------------------------- search
    "options_found": {
        "en": "I found {count} options. {list}. Which one?",
        "hi": "मुझे {count} विकल्प मिले. {list}. कौन सा?",
        "kn": "ನನಗೆ {count} ಆಯ್ಕೆ ಸಿಕ್ಕಿವೆ. {list}. ಯಾವುದು?",
    },
    "options_found_budget": {
        "en": "Within {budget} rupees I found {count} options. {list}. Which one?",
        "hi": "{budget} रुपये में {count} विकल्प मिले. {list}. कौन सा?",
        "kn": "{budget} ರೂಪಾಯಿಯಲ್ಲಿ {count} ಆಯ್ಕೆ ಸಿಕ್ಕಿವೆ. {list}. ಯಾವುದು?",
    },
    "no_results": {
        "en": "I could not find {dish} in that budget. Should I raise the budget?",
        "hi": "इस बजट में {dish} नहीं मिला. बजट बढ़ाऊँ?",
        "kn": "ಈ ಬಜೆಟ್‌ನಲ್ಲಿ {dish} ಸಿಗಲಿಲ್ಲ. ಬಜೆಟ್ ಹೆಚ್ಚಿಸಲೇ?",
    },
    "no_results_dish": {
        "en": "I could not find that dish. Try another dish or cuisine?",
        "hi": "वह खाना नहीं मिला. दूसरा खाना या cuisine बताइए?",
        "kn": "ಆ ತಿನಿಸು ಸಿಗಲಿಲ್ಲ. ಬೇರೆ ತಿನಿಸು ಅಥವಾ cuisine ಹೇಳಿ?",
    },
    "refine_applied": {
        "en": "Okay, updated the search. {list}. Which one?",
        "hi": "ठीक है, खोज बदल दी. {list}. कौन सा?",
        "kn": "ಸರಿ, ಹುಡುಕಾಟ ಬದಲಿಸಿದೆ. {list}. ಯಾವುದು?",
    },
    "budget_raised": {
        "en": "Okay, searching without the budget limit. {list}. Which one?",
        "hi": "ठीक है, बिना बजट के खोज रहा हूँ. {list}. कौन सा?",
        "kn": "ಸರಿ, ಬಜೆಟ್ ಇಲ್ಲದೆ ಹುಡುಕುತ್ತಿದ್ದೇನೆ. {list}. ಯಾವುದು?",
    },
    "new_restaurant_note": {
        "en": "That item is from another restaurant, so I cleared the old cart.",
        "hi": "यह दूसरे रेस्टोरेंट से है, इसलिए पुराना कार्ट खाली किया.",
        "kn": "ಇದು ಬೇರೆ ರೆಸ್ಟೋರೆಂಟ್‌ನಿಂದ, ಹಳೆಯ ಕಾರ್ಟ್ ಖಾಲಿ ಮಾಡಿದೆ.",
    },
    "over_budget": {
        "en": "This is {total} rupees, over your {budget} rupee budget. Say yes to continue anyway.",
        "hi": "यह {total} रुपये है, आपके {budget} रुपये बजट से ज़्यादा. फिर भी ऑर्डर करने के लिए हाँ कहिए.",
        "kn": "ಇದು {total} ರೂಪಾಯಿ, ನಿಮ್ಮ {budget} ರೂಪಾಯಿ ಬಜೆಟ್‌ಗಿಂತ ಹೆಚ್ಚು. ಆದರೂ ಆರ್ಡರ್ ಮಾಡಲು ಹೌದು ಎನ್ನಿ.",
    },
    "what_to_change": {
        "en": "Okay. What should I change: the dish, quantity, payment or address?",
        "hi": "ठीक है. क्या बदलूँ: खाना, मात्रा, भुगतान या पता?",
        "kn": "ಸರಿ. ಏನು ಬದಲಾಯಿಸಲಿ: ತಿನಿಸು, ಪ್ರಮಾಣ, ಪಾವತಿ ಅಥವಾ ವಿಳಾಸ?",
    },
    # --------------------------------------------------------------------- quantity
    "ask_quantity": {
        "en": "{item} is {price} rupees. How many?",
        "hi": "{item} {price} रुपये है. कितने चाहिए?",
        "kn": "{item} {price} ರೂಪಾಯಿ. ಎಷ್ಟು ಬೇಕು?",
    },
    "quantity_set": {
        "en": "Added {quantity} x {item}. Your total is {total} rupees.",
        "hi": "{quantity} x {item} जोड़ दिया. कुल {total} रुपये.",
        "kn": "{quantity} x {item} ಸೇರಿಸಿದೆ. ಒಟ್ಟು {total} ರೂಪಾಯಿ.",
    },
    "ask_quantity_followup": {
        "en": "How many {item} would you like?",
        "hi": "कितने {item} चाहिए?",
        "kn": "ಎಷ್ಟು {item} ಬೇಕು?",
    },
    # ------------------------------------------------------------------------ cart
    "cart_summary": {
        "en": "Your cart has {items}. Total is {total} rupees.",
        "hi": "कार्ट में {items} है. कुल {total} रुपये.",
        "kn": "ಕಾರ್ಟ್‌ನಲ್ಲಿ {items} ಇದೆ. ಒಟ್ಟು {total} ರೂಪಾಯಿ.",
    },
    "nothing_in_cart": {
        "en": "Your cart is empty. What should I add?",
        "hi": "कार्ट खाली है. क्या जोड़ूँ?",
        "kn": "ಕಾರ್ಟ್ ಖಾಲಿ ಇದೆ. ಏನು ಸೇರಿಸಲಿ?",
    },
    "cart_cleared": {
        "en": "Cleared the cart. What would you like instead?",
        "hi": "कार्ट खाली कर दिया. इसके बजाय क्या लें?",
        "kn": "ಕಾರ್ಟ್ ಖಾಲಿ ಮಾಡಿದೆ. ಬದಲಾಗಿ ಏನು ಬೇಕು?",
    },
    "item_removed": {
        "en": "Removed {item}. Cart total is {total} rupees.",
        "hi": "{item} हटा दिया. कार्ट कुल {total} रुपये.",
        "kn": "{item} ತೆಗೆದೆ. ಕಾರ್ಟ್ ಒಟ್ಟು {total} ರೂಪಾಯಿ.",
    },
    # -------------------------------------------------------------------- payment
    "ask_payment": {
        "en": "How would you like to pay: UPI or cash on delivery?",
        "hi": "भुगतान कैसे करेंगे: UPI या cash on delivery?",
        "kn": "ಹಣ ಹೇಗೆ ಕೊಡುತ್ತೀರಿ: UPI ಅಥವಾ cash on delivery?",
    },
    "payment_set": {
        "en": "Got it, {mode}. Now confirm the delivery address: {address}. Is that correct?",
        "hi": "ठीक है, {mode}. डिलीवरी पता: {address}. सही है?",
        "kn": "ಸರಿ, {mode}. ಡೆಲಿವರಿ ವಿಳಾಸ: {address}. ಸರಿನಾ?",
    },
    "payment_upi": {"en": "UPI", "hi": "UPI", "kn": "UPI"},
    "payment_cod": {
        "en": "cash on delivery",
        "hi": "कैश ऑन डिलीवरी",
        "kn": "ಕ್ಯಾಶ್ ಆನ್ ಡೆಲಿವರಿ",
    },
    "need_payment_first": {
        "en": "First tell me the payment mode: UPI or cash on delivery?",
        "hi": "पहले बताइए: UPI या cash on delivery?",
        "kn": "ಮೊದಲು ಹೇಳಿ: UPI ಅಥವಾ cash on delivery?",
    },
    # -------------------------------------------------------------------- address
    "ask_address": {
        "en": "Should I deliver to {address}?",
        "hi": "क्या {address} पर डिलीवरी करूँ?",
        "kn": "{address} ಗೆ ಡೆಲಿವರಿ ಮಾಡಲೇ?",
    },
    "address_confirmed": {
        "en": "Address confirmed. {bill}. Say yes to place the order.",
        "hi": "पता कन्फर्म. {bill}. ऑर्डर करने के लिए हाँ कहिए.",
        "kn": "ವಿಳಾಸ ಕನ್ಫರ್ಮ್. {bill}. ಆರ್ಡರ್ ಮಾಡಲು ಹೌದು ಎನ್ನಿ.",
    },
    "need_address_first": {
        "en": "First confirm the delivery address: {address}. Is that correct?",
        "hi": "पहले पता कन्फर्म करें: {address}. सही है?",
        "kn": "ಮೊದಲು ವಿಳಾಸ ಕನ್ಫರ್ಮ್ ಮಾಡಿ: {address}. ಸರಿನಾ?",
    },
    # --------------------------------------------------------------------- confirm
    "confirm_order_full": {
        "en": "{items}. {bill}. Delivery to {address}. Say yes to place the order.",
        "hi": "{items}. {bill}. {address} पर डिलीवरी. ऑर्डर के लिए हाँ कहिए.",
        "kn": "{items}. {bill}. {address} ಗೆ ಡೆಲಿವರಿ. ಆರ್ಡರ್‌ಗೆ ಹೌದು ಎನ್ನಿ.",
    },
    "await_confirmation": {
        "en": "Please say yes to confirm, or no to change something.",
        "hi": "कन्फर्म करने के लिए हाँ कहिए, या बदलने के लिए ना.",
        "kn": "ಕನ್ಫರ್ಮ್ ಮಾಡಲು ಹೌದು ಎನ್ನಿ, ಬದಲಾಯಿಸಲು ಇಲ್ಲ.",
    },
    "order_placed": {
        "en": "Order placed! Order number {order_id}, {eta} minutes. Paying by {mode}. Thank you!",
        "hi": "ऑर्डर हो गया! ऑर्डर नंबर {order_id}, {eta} मिनट. भुगतान {mode}. धन्यवाद!",
        "kn": "ಆರ್ಡರ್ ಆಯಿತು! ಆರ್ಡರ್ ನಂಬರ್ {order_id}, {eta} ನಿಮಿಷ. ಪಾವತಿ {mode}. ಧನ್ಯವಾದ!",
    },
    "order_failed": {
        "en": "I could not place the order. Please try again.",
        "hi": "ऑर्डर नहीं हो पाया. फिर कोशिश करें.",
        "kn": "ಆರ್ಡರ್ ಆಗಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
    },
    # -------------------------------------------------------------------- tracking
    "tracking": {
        "en": "Order {order_id} is {status}. Arriving in about {eta} minutes.",
        "hi": "ऑर्डर {order_id} {status} है. लगभग {eta} मिनट में पहुँचेगा.",
        "kn": "ಆರ್ಡರ್ {order_id} {status} ಇದೆ. ಸುಮಾರು {eta} ನಿಮಿಷದಲ್ಲಿ ಬರುತ್ತದೆ.",
    },
    "not_tracking": {
        "en": "I do not have an active order for you yet.",
        "hi": "आपका कोई चालू ऑर्डर नहीं है.",
        "kn": "ನಿಮ್ಮ ಯಾವುದೇ ಆರ್ಡರ್ ಇಲ್ಲ.",
    },
    # ------------------------------------------------------------------- history
    "repeat_last": {
        "en": "Repeating your last order: {items}. Total {total} rupees. {payment_line} Shall I place it?",
        "hi": "पिछला ऑर्डर दोहरा रहा हूँ: {items}. कुल {total} रुपये. {payment_line} ऑर्डर करूँ?",
        "kn": "ಕೊನೆಯ ಆರ್ಡರ್ ಪುನಃ: {items}. ಒಟ್ಟು {total} ರೂಪಾಯಿ. {payment_line} ಆರ್ಡರ್ ಮಾಡಲೇ?",
    },
    "no_last_order": {
        "en": "I could not find a past order. What would you like today?",
        "hi": "पिछला ऑर्डर नहीं मिला. आज क्या लेंगे?",
        "kn": "ಹಿಂದಿನ ಆರ್ಡರ್ ಸಿಗಲಿಲ್ಲ. ಇವತ್ತು ಏನು ಬೇಕು?",
    },
    # --------------------------------------------------------------------- cancel
    "cancelled_pending": {
        "en": "Cancelled. Nothing was ordered. What would you like instead?",
        "hi": "रद्द कर दिया. कुछ ऑर्डर नहीं हुआ. इसके बजाय क्या लें?",
        "kn": "ರದ್ದು ಮಾಡಿದೆ. ಏನೂ ಆರ್ಡರ್ ಆಗಿಲ್ಲ. ಬದಲಾಗಿ ಏನು ಬೇಕು?",
    },
    "cancel_confirmed_order": {
        "en": "This order is already placed. Please use the order page to cancel it.",
        "hi": "यह ऑर्डर हो चुका है. रद्द करने के लिए ऑर्डर पेज देखें.",
        "kn": "ಈ ಆರ್ಡರ್ ಆಗಿದೆ. ರದ್ದು ಮಾಡಲು ಆರ್ಡರ್ ಪೇಜ್ ನೋಡಿ.",
    },
    # ---------------------------------------------------------------------- bills
    "bill_item_total": {"en": "Food {amount} rupees", "hi": "खाना {amount} रुपये", "kn": "ಆಹಾರ {amount} ರೂಪಾಯಿ"},
    "bill_discount": {
        "en": "offer {code} discount {amount}",
        "hi": "ऑफ़र {code} छूट {amount}",
        "kn": "ಆಫರ್ {code} ರಿಯಾಯಿತಿ {amount}",
    },
    "bill_packaging": {"en": "packaging {amount}", "hi": "पैकेजिंग {amount}", "kn": "ಪ್ಯಾಕಿಂಗ್ {amount}"},
    "bill_delivery": {"en": "delivery {amount}", "hi": "डिलीवरी {amount}", "kn": "ಡೆಲಿವರಿ {amount}"},
    "bill_platform": {"en": "platform fee {amount}", "hi": "प्लेटफ़ॉर्म फीस {amount}", "kn": "ಪ್ಲಾಟ್‌ಫಾರ್ಮ್ ಶುಲ್ಕ {amount}"},
    "bill_gst": {"en": "taxes {amount}", "hi": "टैक्स {amount}", "kn": "ತೆರಿಗೆ {amount}"},
    "bill_total": {"en": "Total {amount} rupees", "hi": "कुल {amount} रुपये", "kn": "ಒಟ್ಟು {amount} ರೂಪಾಯಿ"},
    "bill_empty": {"en": "Your cart is empty.", "hi": "कार्ट खाली है.", "kn": "ಕಾರ್ಟ್ ಖಾಲಿ ಇದೆ."},
    "payment_line_pending": {
        "en": "Payment mode is not set yet.",
        "hi": "भुगतान तरीका तय नहीं है.",
        "kn": "ಪಾವತಿ ವಿಧಾನ ಇನ್ನೂ ಇಲ್ಲ.",
    },
    # -------------------------------------------------------------------- statuses
    "status_confirmed": {"en": "confirmed", "hi": "कन्फर्म", "kn": "ಕನ್ಫರ್ಮ್"},
    "status_preparing": {"en": "being prepared", "hi": "तैयार हो रहा है", "kn": "ತಯಾರಾಗುತ್ತಿದೆ"},
    "status_out_for_delivery": {
        "en": "out for delivery",
        "hi": "डिलीवरी के लिए निकला",
        "kn": "ಡೆಲಿವರಿಗೆ ಹೊರಟಿದೆ",
    },
    "status_delivered": {"en": "delivered", "hi": "पहुँच गया", "kn": "ತಲುಪಿದೆ"},
    "status_cancelled": {"en": "cancelled", "hi": "रद्द", "kn": "ರದ್ದು"},
    # ---------------------------------------------------------------------- misc
    "language_switched": {
        "en": "Okay, I will speak in English.",
        "hi": "ठीक है, अब हिंदी में बोलूँगा.",
        "kn": "ಸರಿ, ಈಗ ಕನ್ನಡದಲ್ಲಿ ಮಾತನಾಡುತ್ತೇನೆ.",
    },
    "yes_word": {"en": "yes", "hi": "हाँ", "kn": "ಹೌದು"},
    "no_word": {"en": "no", "hi": "ना", "kn": "ಇಲ್ಲ"},
}

SUPPORTED_LANGUAGES = ("en", "hi", "kn")
LANGUAGE_NAMES = {"en": "English", "hi": "हिंदी", "kn": "ಕನ್ನಡ", "ta": "தமிழ்", "te": "తెలుగు", "mixed": "Mixed"}

_CONNECTOR = {
    "en": " and ",
    "hi": " और ",
    "kn": " ಮತ್ತು ",
}


def normalize_language(language: str | None) -> str:
    lang = (language or "en").strip().lower()
    return lang if lang in SUPPORTED_LANGUAGES else "en"


def t(key: str, language: str | None = "en", **params: object) -> str:
    """Render a reply template. Falls back to English, then to the key itself."""
    lang = normalize_language(language)
    entry = TEMPLATES.get(key)
    if not entry:
        return key
    template = entry.get(lang) or entry.get("en") or key
    try:
        return template.format(**params)
    except (KeyError, IndexError):
        return template


def join(items: list[str], language: str | None = "en") -> str:
    clean = [i for i in items if i]
    lang = normalize_language(language)
    if not clean:
        return ""
    if len(clean) == 1:
        return clean[0]
    return (", ".join(clean[:-1])) + _CONNECTOR[lang] + clean[-1]


def money(value: float) -> int:
    return int(round(value))

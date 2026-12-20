import logging
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from serving.config import get_settings, is_gemini_configured
from serving.engine import logger as engine_logger
from serving.engine import predict
from serving.schemas import PredictRequest


@dataclass(frozen=True)
class EvaluationCase:
    text: str
    language: str
    intent: str
    state: dict[str, Any]
    expected_slots: dict[str, Any]


CASES = (
    EvaluationCase("Find masala dosa", "en", "search_food", {}, {"dish": "masala dosa"}),
    EvaluationCase("I'd like idli", "en", "search_food", {}, {"dish": "idli"}),
    EvaluationCase(
        "Masala dosa under 200 rupees",
        "en",
        "search_food",
        {},
        {"dish": "masala dosa", "budget": 200},
    ),
    EvaluationCase(
        "Something cheaper",
        "en",
        "refine_search",
        {"current_dish": "dosa", "budget": 250},
        {"dish": "dosa"},
    ),
    EvaluationCase(
        "Make it two plates",
        "en",
        "set_quantity",
        {"current_dish": "idli"},
        {"dish": "idli", "quantity": 2},
    ),
    EvaluationCase("Cash on delivery please", "en", "choose_payment", {}, {"payment_mode": "cod"}),
    EvaluationCase("Where is my order?", "en", "track_order", {}, {}),
    EvaluationCase("Hmm, maybe", "en", "unknown", {}, {}),
    EvaluationCase("ಒಂದು ದೋಸೆ ಬೇಕು", "kn", "search_food", {}, {"dish": "ದೋಸೆ"}),
    EvaluationCase("ಇಡ್ಲಿ ಕೊಡಿ", "kn", "search_food", {}, {"dish": "ಇಡ್ಲಿ"}),
    EvaluationCase(
        "200 ರೂಪಾಯಿಯೊಳಗೆ ಬಿರಿಯಾನಿ ಬೇಕು",
        "kn",
        "search_food",
        {},
        {"budget": 200},
    ),
    EvaluationCase(
        "ಎರಡು ಪ್ಲೇಟ್ ಮಾಡಿ",
        "kn",
        "set_quantity",
        {"current_dish": "ಇಡ್ಲಿ"},
        {"quantity": 2},
    ),
    EvaluationCase("ನಗದು ಪಾವತಿ ಮಾಡಿ", "kn", "choose_payment", {}, {"payment_mode": "cod"}),
    EvaluationCase("ನನ್ನ ಆರ್ಡರ್ ಎಲ್ಲಿದೆ?", "kn", "track_order", {}, {}),
    EvaluationCase("मुझे मसाला डोसा चाहिए", "hi", "search_food", {}, {"dish": "मसाला डोसा"}),
    EvaluationCase("एक इडली दीजिए", "hi", "search_food", {}, {"dish": "इडली"}),
    EvaluationCase(
        "200 रुपये के अंदर बिरयानी",
        "hi",
        "search_food",
        {},
        {"budget": 200},
    ),
    EvaluationCase(
        "दो प्लेट कर दो",
        "hi",
        "set_quantity",
        {"current_dish": "इडली"},
        {"quantity": 2},
    ),
    EvaluationCase("कैश ऑन डिलीवरी", "hi", "choose_payment", {}, {"payment_mode": "cod"}),
    EvaluationCase("मेरा ऑर्डर कहाँ है?", "hi", "track_order", {}, {}),
    EvaluationCase(
        "One masala dosa beku",
        "mixed",
        "search_food",
        {},
        {"dish": "masala dosa"},
    ),
    EvaluationCase(
        "Thoda sasta dosa dikhao",
        "mixed",
        "refine_search",
        {"current_dish": "dosa"},
        {"dish": "dosa"},
    ),
    EvaluationCase("COD kar do", "mixed", "choose_payment", {}, {"payment_mode": "cod"}),
    EvaluationCase(
        "Same as last time",
        "mixed",
        "repeat_last_order",
        {"cart": [{"dish": "idli"}]},
        {},
    ),
)


class FallbackDetector(logging.Handler):
    def __init__(self) -> None:
        super().__init__(level=logging.WARNING)
        self.used = False

    def emit(self, record: logging.LogRecord) -> None:
        if record.getMessage().startswith("Rule-based NLU fallback executed"):
            self.used = True


def run_evaluation() -> int:
    if not is_gemini_configured(get_settings()):
        print(
            "Live evaluation requires GEMINI_API_KEY and GEMINI_MODEL in ml/.env.",
            file=sys.stderr,
        )
        return 2

    detector = FallbackDetector()
    engine_logger.addHandler(detector)
    completed: list[tuple[EvaluationCase, Any]] = []
    fallback_count = 0
    try:
        for index, case in enumerate(CASES, start=1):
            detector.used = False
            result = predict(
                PredictRequest(
                    text=case.text,
                    language_hint=case.language,
                    state=case.state,
                )
            )
            if detector.used:
                fallback_count += 1
                print(f"{index:02d}/{len(CASES)} FALLBACK intent={result.intent}")
                continue
            completed.append((case, result))
            print(f"{index:02d}/{len(CASES)} GEMINI intent={result.intent}")
    finally:
        engine_logger.removeHandler(detector)

    if not completed:
        print(f"No Gemini responses scored; fallback requests excluded: {fallback_count}.")
        return 1

    correct_intents = sum(result.intent == case.intent for case, result in completed)
    slot_checks = [
        result.slots.model_dump()[slot] == expected
        for case, result in completed
        for slot, expected in case.expected_slots.items()
    ]
    complete_cases = sum(
        result.intent == case.intent
        and all(result.slots.model_dump()[slot] == value for slot, value in case.expected_slots.items())
        for case, result in completed
    )
    print(f"Gemini responses scored: {len(completed)}/{len(CASES)}")
    print(f"Fallback responses excluded: {fallback_count}")
    print(f"Intent accuracy: {correct_intents / len(completed):.1%}")
    if slot_checks:
        print(f"Expected-slot accuracy: {sum(slot_checks) / len(slot_checks):.1%}")
    print(f"Intent + expected slots exact: {complete_cases / len(completed):.1%}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_evaluation())

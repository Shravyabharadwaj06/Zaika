# Test Conversations

End-to-end scripted dialogues, one JSON file per scenario. They are executed by `tests/backend/test_conversations.py` through the real backend API (`POST /api/session`, `POST /api/voice/turn`) with the rule-based NLU stub, so they double as multilingual regression tests and as documentation of expected behaviour.

## Fixture format

```json
{
  "name": "01_happy_path_english",
  "description": "Order idli with cash on delivery, then track the order.",
  "language": "en",
  "turns": [
    {
      "text": "show me idli",
      "expect": {
        "intent": "search_food",
        "stage": "options",
        "ask": "select_option",
        "cart_empty": true,
        "events_include": ["options"]
      }
    }
  ]
}
```

Supported keys:

- Top level: `name`, `description`, `language` (`en` / `hi` / `kn`), `turns`.
- Each turn: `text` and/or `audio_base64` (e.g. empty audio to simulate ASR failure), optional `language` override for that turn, and `expect`.
- `expect` checks (all optional): `intent`, `stage`, `language`, `ask`, `order` (boolean — whether this turn placed an order), `cart_empty`, `needs_text_input`, `reply_contains` (list of substrings), `events_include` (list of UI event types).

## Scenarios (18)

| # | File | What it proves |
|---|---|---|
| 01 | `01_happy_path_english.json` | Full English order: search → option → quantity 2 → COD → address → full bill → yes → track |
| 02 | `02_happy_path_hindi.json` | Same happy path in Hindi |
| 03 | `03_happy_path_kannada.json` | Same happy path in Kannada |
| 04 | `04_budget_idli_cheaper.json` | Budget search, correction to the cheaper option, over-budget warning needs a second yes |
| 05 | `05_budget_too_low.json` | No biryani fits ₹150; accepting the offer raises the budget |
| 06 | `06_language_switch_en_to_kn.json` | Start in English, switch to Kannada by voice, finish in Kannada |
| 07 | `07_unclear_then_recover.json` | Unclear utterance → clarifying question, then recovery |
| 08 | `08_cancel_and_restart.json` | Cancel a pending cart by voice, then order a different dish |
| 09 | `09_repeat_last_order.json` | Repeat the previous order; it still needs a fresh yes |
| 10 | `10_no_payment_shortcut.json` | Saying yes before choosing a payment mode must not place the order |
| 11 | `11_veg_filter.json` | Vegetarian biryani search returns only veg options |
| 12 | `12_asr_empty_text_fallback.json` | Empty ASR result → `needs_text_input=true`, repeat request |
| 13 | `13_hindi_budget_over.json` | Hindi budget search; two plates exceeds the budget and needs an extra yes |
| 14 | `14_kannada_refine_veg.json` | Kannada search refined with a veg-only constraint |
| 15 | `15_hinglish_mixed.json` | Code-mixed Hindi-English utterance with quantity and budget |
| 16 | `16_payment_changed_mid_flow.json` | Change payment from UPI to cash on delivery before confirming |
| 17 | `17_unknown_item_then_search.json` | Unknown dish gets a clarifying question; a real dish works |
| 18 | `18_wrong_item_correction.json` | Cancel a wrong pick mid-flow, then order the right dish |

Run: `backend/.venv/bin/python -m pytest tests/backend/test_conversations.py -q` (from the repo root).

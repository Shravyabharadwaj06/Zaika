# Demo Script

A 3–5 minute walkthrough showing voice-first ordering, multilingual support, safety guardrails, hybrid touch + voice, and fallbacks. The whole script works with **no API keys** (rule-based NLU + browser speech + mock data).

**Before the demo**

```bash
scripts/setup.sh
scripts/run_all.sh        # backend :8000, frontend :5173, model :8001 if available
```

- Open http://localhost:5173 in Chrome/Edge, allow microphone access if you want to speak; you can also **type** every line into the voice panel's text box (the full panel is docked on Home; on other pages tap the floating orange mic to open it).
- Check the panel header says **Live voice channel** (green dot). "REST fallback" also works.
- Keep `curl http://127.0.0.1:8000/api/health` handy to show provider/NLU status if asked.
- If the room is noisy, have a backup recording or rely on typing — the transcript bubbles make the flow easy to follow.

---

## 1. Hook (20 s)

> "Most food apps assume you can read English menus, navigate categories and type. Zaika lets you just say what you want — in English, Hindi or Kannada — and it confirms every rupee before ordering."

Show the **Home page**: hero with example prompts, cuisine categories, and 15 Bengaluru restaurants (24 restaurants across four serviceable cities in total). Point to the assistant greeting: *"Hi Divya! What would you like to order today?"*

## 2. Happy path — English voice order (~90 s)

Speak (or type) each line. Watch the transcript bubbles, option cards and spoken reply.

| Say | Expected assistant behaviour / screen |
|---|---|
| "show me dosa" | Reads 3 options with prices and restaurant names; **"Zaika found these for you"** cards appear on Home. |
| Tap mic again: "first" | "Masala Dosa is 90 rupees. How many?" — stage `quantity`, quick-reply chips `1 / 2 / 3`. |
| "2" | "Added 2 x Masala Dosa. Your total is 241 rupees. How would you like to pay: UPI or cash on delivery?" — cart badge updates. |
| "cash on delivery" | "Got it, cash on delivery. Now confirm the delivery address: Home: Flat 302, Sri Krishna Residency, Indiranagar…" — payment/address picked, **no order yet**. |
| "yes" | Address confirmed. Assistant **reads the full bill**: Food 180, packaging 12, delivery 35, platform fee 5, taxes 9, total 241 rupees, then "Say yes to place the order." |
| *(optional)* "hmm" | Assistant does **not** order; re-asks for a clear yes. (Great safety moment.) |
| "yes" | "Order placed! Order number ZK-XXXXXX, 25 minutes…" → app navigates to `/tracking/ZK-XXXXXX`, timeline shows **Order confirmed** and "Arriving in about 25 min". |

**Talking point:** every turn is one question; the assistant never assumes the quantity, payment or final confirmation.

## 3. Live tracking (~20 s)

| Say | Expected |
|---|---|
| "where is my order?" | Reads the order id, status and ETA ("Order ZK-XXXXXX is confirmed. Arriving in about 25 minutes.") and shows the tracking page. |

The tracking page polls every 3 s; with `TRACKING_STAGE_SECONDS=30` the timeline advances confirmed → preparing → out for delivery → delivered while you keep talking. (For a faster demo set `TRACKING_STAGE_SECONDS=10` in `.env`.)

## 4. Budget + correction guardrails (~45 s)

| Say | Expected |
|---|---|
| "idli under 100" | "Within 100 rupees I found 3 options…" — only items priced ≤ ₹100. |
| "no, the cheaper one" | Switches to the cheapest option and asks how many. |
| "3" | Adds 3, reads the total, asks payment. |
| "upi" | Payment set, asks to confirm address. |
| "yes" | Address confirmed; full bill is read aloud; asks for the final yes. |
| "yes" | Because the total is **over the ₹100 budget**, the assistant warns ("This is … rupees, over your 100 rupee budget. Say yes to continue anyway.") and does **not** place it yet. |
| "yes" again | Now places the order. |

**Talking point:** over-budget orders require an extra conscious "yes" after the warning; a correction ("cheaper one") is understood mid-flow.

## 5. Multilingual + language switch (~40 s)

Option A — **Kannada from the start:** tap `ಕ` in the panel header (or say "Kannada"):

| Say | Expected |
|---|---|
| "ಇಡ್ಲಿ ಬೇಕು" | Kannada reply listing options ("ನನಗೆ 3 ಆಯ್ಕೆ ಸಿಕ್ಕಿವೆ…"). |
| "ಮೊದಲನೇ" | "…ಎಷ್ಟು?" (quantity) |
| "ಎರಡು" | Total spoken, payment asked. |
| "ಕ್ಯಾಶ್ ಆನ್ ಡೆಲಿವರಿ" | Address confirmation asked. |
| "ಹೌದು" → "ಹೌದು" | Address confirmed, bill read, then placed. |
| "ನನ್ನ ಆರ್ಡರ್ ಎಲ್ಲಿದೆ" | Kannada tracking reply. |

Option B — **Switch mid-conversation:** start in English with "show me dosa", then say **"Kannada"** — the assistant replies in Kannada, options stay on screen, and you finish with "ಮೊದಲನೇ" → "ಎರಡು" → "ಯುಪಿಐ" → "ಹೌದು" → "ಹೌದು".

Hindi shortcut: tap `हिं` and try "मुझे इडली चाहिए" → "पहला" → "दो" → "कैश ऑन डिलीवरी" → "हाँ" → "हाँ" → "मेरा ऑर्डर कहाँ है".

Mixed: "mujhe ek idli under 100 chahiye" is handled as code-mixed Hinglish (see `tests/conversations/15_hinglish_mixed.json`).

## 6. Hybrid touch + voice (~45 s)

1. Reload Home (fresh session). Say/type "idli under 100".
2. On the first option card tap **Add** → tap the restaurant name link → restaurant page opens with the item highlighted and the sticky **View Cart** bar showing count and ₹ total.
3. Tap the cart bar → **Cart** page shows the live bill breakdown: Item total, Packaging, Delivery, Platform fee, GST, **To pay**.
4. In the cart or checkout, apply **WELCOME50** in the coupon box: discount appears as its own bill line, GST is recalculated on the discounted subtotal and the total drops. Remove it and re-apply to show the live update.
5. **Proceed to checkout** → pick **Cash on Delivery** (the **Place order** button is disabled until a payment method is chosen — same rule as voice) → **Place order** → tracking page for the new order.
6. Go back to Home/cart: cart is empty after ordering.
7. Tap the floating mic and ask "where is my order?" — it knows the touch order too (same session cart/order).

**Talking point:** voice and touch are not two apps — they share one session, one cart, one bill and one order history.

## 7. Multi-city location, profile and offers (~60 s)

1. Tap the header location. The dialog lists saved addresses (**Home**, **College**, **Family Home** in Mysuru) and four serviceable cities. Pick **Family Home** → Home reloads with Mysuru restaurants and the greeting updates to the area (`Gokulam`). Pick **Bengaluru → Home** to return.
2. Open the location dialog again → **Explore cities** → **Mangaluru** → **Kadri** (pincode autofills `575003`). Home now shows Mangaluru restaurants only; no saved address is selected yet.
3. Add a dish from a Mangaluru restaurant and go to **Checkout**: the page explains that an address in Mangaluru is needed, hides out-of-city addresses and offers an inline address form. Save a Mangaluru address → it becomes the session address → apply **COASTAL15** (15% capped) → pick **Cash on Delivery** → **Place order** → tracking shows the Mangaluru address and discounted total.
4. Open **Offers** in the header: offers filter by the active city; city-specific offers such as **MYSURU40** appear when Mysuru is selected. Try an ineligible code in cart to show the backend explanation (e.g. minimum subtotal or wrong restaurant/city).
5. Open **Profile** (header greeting): edit name/phone/language → **Save profile**; the greeting updates immediately. Add an address with city/area selection and pincode autofill, edit it, set another address as **Default**, then delete an address (the default falls back to the next one). Profile and address changes survive a backend restart in SQLite.

**Talking point:** every location is browsable, but checkout is safe: orders can only be placed to a saved address in the city you are ordering from, and offers are validated server-side.

## 8. Fallbacks (~30 s, optional)

| Demo | How | What to point out |
|---|---|---|
| Model offline | Run `SKIP_MODEL=1 scripts/run_all.sh` (or stop `:8001`) | Turns still work; bubbles show a "RULE-BASED FALLBACK · MODEL OFFLINE" tag and `/api/health` shows `nlu.reachable: false`. |
| Unclear input | Say/type "hmm" or "asdf" | Clarifying question; state is preserved and you recover with a real command. |
| ASR empty | Tap mic, stay silent, tap stop | Reply asks to repeat, text field gets focus and a notice appears (`needs_text_input`). |
| Vague yes | At the bill confirmation say "maybe later" / "hmm" | No order is placed. |
| MCP unavailable | Set `FOOD_PROVIDER=swiggy_mcp` without a URL/token | Backend logs a warning, `/api/health` still reports `mock`, app keeps working. |

## 9. Wrap-up (~15 s)

- Show `/api/health` or the test summary: **73 backend tests** including **18 conversation fixtures** in English/Hindi/Kannada/Hinglish, plus multi-city, profile/address, offers and order persistence coverage, plus the TypeScript-safe production build.
- Person B's slide: Gemini-backed `/predict` vs rule-based baseline by language (`ml/evaluation`).
- Close on: *"Voice-first, multilingual, budget-aware, and safe — it never orders without a clear yes. Don't navigate. Just speak."*

---

## Backup

- Pre-record a screen capture of sections 2–7 (with audio) and keep it in `docs/images/` or linked from the submission; if the mic or network misbehaves live, play the clip and narrate over it.
- A typed dry run of every line above also demos the full product without a microphone.
- Reset between runs: restart the backend (clears in-memory sessions) or just reload the page (new session); the cart starts empty.

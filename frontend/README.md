# Frontend (Person A)

React 18 + Vite 5 + TypeScript + Tailwind CSS. Swiggy-style food ordering UI matching Swiggy's current palette (`#ff5200` orange, `#02060c` ink, `#686b78` grey, `#1ba672` rating green), rounded geometric Poppins type, food-photo category circles/cards and large tap targets, with the **Zaika voice panel** docked on Home and a floating mic on every other page. Local food photos live in `public/food/` (credits in `public/food/CREDITS.md`).

## Run

```bash
npm install
npm run dev        # http://localhost:5173  (Vite proxies /api and /ws to the backend)
npm run build      # tsc --noEmit && vite build → dist/
npm run preview    # serve the production build on :4173
npm run typecheck  # tsc --noEmit
```

Production (Vercel): set the project Root Directory to `frontend` and `VITE_API_BASE` to the backend origin. `vercel.json` rewrites SPA routes (`/restaurant/:id`, `/cart`, `/checkout`, `/tracking/:orderId`, `/offers`, `/profile`) to `index.html` so deep links and refreshes work. A static build can be served from any host with the same fallback rule.

Dev proxy: `VITE_DEV_BACKEND` (default `http://127.0.0.1:8000`) is read by `vite.config.ts` and forwards `/api` and `/ws` (WebSocket upgrade included).

## Environment

| Variable | Default | Meaning |
|---|---|---|
| `VITE_API_BASE` | empty | Backend origin for built/deployed bundles, e.g. `https://zaika-api.onrender.com`. Empty → relative `/api/...` via the dev proxy. |
| `VITE_WS_URL` | empty | Explicit WebSocket URL. Empty → derived from `VITE_API_BASE`, or same-origin `/ws`. |
| `VITE_DEV_BACKEND` | `http://127.0.0.1:8000` | Vite dev-server proxy target only (Docker compose sets `http://backend:8000`). |

## Structure

```
src/
├── main.tsx               React root + BrowserRouter + AppProvider
├── App.tsx                Boot/error states + routes: /, /restaurant/:id, /cart, /checkout, /tracking, /tracking/:orderId, /offers, /profile
├── index.css              Tailwind layers, reduced-motion + focus-visible defaults
├── types.ts               Shared TypeScript types mirroring the backend contract (locations, profile, addresses, offers, bills)
├── lib/
│   ├── config.ts          API_BASE, apiUrl(), wsUrl(sessionId, language)
│   ├── api.ts             Typed REST client (session, turn, locations, restaurants, search, profile/addresses, offers, cart, orders, track)
│   ├── speech.ts          Browser TTS (speechSynthesis) playback of reply text / base64 audio
│   └── recorder.ts        MediaRecorder push-to-talk capture → base64 webm
├── state/
│   └── AppContext.tsx     Session boot (location + addresses), WebSocket + REST fallback turns, message/turn state, city/address/profile actions, cart + offer actions, placeOrder, trackOrder, speech, event handling
├── components/
│   ├── Header.tsx         Brand, delivery location picker trigger, Offers link, profile greeting, search box, cart badge
│   ├── LocationModal.tsx  Saved addresses + searchable explore-cities/areas dialog, city tabs, area autofill
│   ├── AddressForm.tsx    Reusable add/edit address form with serviceable city/area selection and pincode autofill
│   ├── CouponBox.tsx      Eligible offers, apply/remove coupon, inline validation errors
│   ├── VoicePanel.tsx     Full assistant on Home (language buttons, transcript bubbles, quick-reply chips, text input, mic, WS status); auto-collapses to floating mic on other routes
│   ├── BillBreakdown.tsx  Item total, offer discount line, packaging, delivery, platform fee, GST, total, free-delivery nudge
│   ├── RestaurantCard.tsx Home restaurant card (rating, cuisines, ETA, cost for two)
│   └── Icons.tsx          Inline SVG icons
└── pages/
    ├── HomePage.tsx       Hero + example prompts, assistant option cards (Add / restaurant link), city-aware categories and restaurant grid
    ├── RestaurantPage.tsx Restaurant header, category-grouped menu, ADD / quantity stepper, highlighted voice pick, sticky View Cart bar
    ├── CartPage.tsx       Cart lines with steppers/remove, CouponBox, bill breakdown, Proceed to checkout
    ├── CheckoutPage.tsx   City-scoped saved addresses with inline add-address form when the city has none, CouponBox, UPI / Cash on Delivery choice (required), bill, Place order
    ├── OffersPage.tsx     Live offer cards filtered by active city/eligibility with quick apply links
    ├── ProfilePage.tsx    Edit name, phone and preferred language; add/edit/delete/default saved addresses
    ├── TrackingPage.tsx   Live status timeline (polls /track every 3s), items, address, payment, discounted bill
    └── Catch-all redirect in App.tsx
```

## Voice flow in the browser

1. On boot `AppContext` calls `POST /api/session` (greeting + user + saved addresses + selected location + cart), then opens `WS /ws?session_id=…&language=…`.
2. Turns go over the WebSocket (`{type:"turn", text}` or `{audio_base64, audio_mime}`) when it is open, otherwise `POST /api/voice/turn` (header shows "Live voice channel" vs "REST fallback"). A 20-second timeout guard resets a stuck "thinking" state.
3. Every `TurnResponse` is applied identically regardless of transport: assistant/user bubbles, `events` (`navigate`, `highlight`, `select`, `cart`, `order_placed`, language…), options, cart/bill/order state, and spoken reply (server audio if present, else `speechSynthesis` with a voice matching `en`/`hi`/`kn`).
4. The **VoicePanel** keeps text input always visible ("type instead") for silent/noisy environments; `needs_text_input` focuses it when ASR returned nothing. Quick-reply chips adapt to the current question (options, quantity, payment, address, final yes/no). On non-Home routes the panel collapses to a floating mic that reopens on tap; voice search and bills use the active session city and applied offer.
5. Language buttons (`EN · हिं · ಕ`) switch the assistant language immediately and tell the backend over WS (`{type:"language"}`).
6. After an order is placed the backend event/route moves to `/tracking/:orderId`; `TrackingPage` polls `GET /api/orders/{id}/track` every 3 seconds and the timeline advances through confirmed → preparing → out_for_delivery → delivered.

## Accessibility & UX notes

- All primary controls are large (≥44px), high-contrast, keyboard focus-visible and labelled in English with `aria-label` / `aria-pressed` / `aria-live` where state changes.
- The transcript region is `aria-live="polite"`; errors are announced.
- Reduced-motion preference disables pulse/bounce animations; a skip link jumps to `#main`.
- Touch checkout enforces the same safety rule as voice: "Place order" stays disabled until a payment method (UPI or Cash on Delivery) is selected and a saved address exists in the selected city; adding one inline clears the city-address guard.
- Coupons are validated by the backend and the discount is displayed as a separate negative bill line before GST; removing or invalidating the offer updates the total immediately.

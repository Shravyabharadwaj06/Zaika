import { Navigate, Route, Routes } from "react-router-dom";
import { Header } from "./components/Header";
import { MicIcon, UtensilsIcon } from "./components/Icons";
import { VoicePanel } from "./components/VoicePanel";
import { CartPage } from "./pages/CartPage";
import { CheckoutPage } from "./pages/CheckoutPage";
import { HomePage } from "./pages/HomePage";
import { OffersPage } from "./pages/OffersPage";
import { ProfilePage } from "./pages/ProfilePage";
import { RestaurantPage } from "./pages/RestaurantPage";
import { TrackingPage } from "./pages/TrackingPage";
import { useApp } from "./state/AppContext";

function Booting() {
  return (
    <div className="flex min-h-[70vh] flex-col items-center justify-center gap-4 px-6 text-center">
      <span className="flex h-16 w-16 animate-pulse items-center justify-center rounded-3xl bg-swiggy text-white shadow-panel" aria-hidden>
        <MicIcon width={30} height={30} />
      </span>
      <div>
        <p className="text-lg font-extrabold text-slate-900">Starting Zaika…</p>
        <p className="mt-1 text-sm text-slate-500">Waking up your voice assistant and checking today&apos;s kitchens.</p>
      </div>
    </div>
  );
}

export default function App() {
  const { ready, bootError } = useApp();

  return (
    <div className="min-h-dvh bg-white text-ink">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[60] focus:rounded-xl focus:bg-slate-900 focus:px-4 focus:py-2 focus:text-white"
      >
        Skip to content
      </a>
      <Header />
      <main id="main" className="min-h-[60vh]">
        {!ready && bootError ? (
          <div className="mx-auto max-w-xl px-4 py-16 text-center">
            <span className="mx-auto flex h-16 w-16 items-center justify-center rounded-3xl bg-orange-50 text-swiggy" aria-hidden>
              <UtensilsIcon width={30} height={30} />
            </span>
            <h1 className="mt-3 text-xl font-extrabold text-slate-900">Zaika cannot reach its kitchen backend</h1>
            <p role="alert" className="mt-2 text-sm text-slate-600">
              {bootError}
            </p>
            <p className="mt-4 rounded-2xl bg-orange-50 px-4 py-3 text-left text-sm text-orange-900">
              Start it locally with <code className="rounded bg-white px-1.5 py-0.5 font-mono text-xs">cd backend &amp;&amp; uvicorn app.main:app --reload</code>{" "}
              (or <code className="rounded bg-white px-1.5 py-0.5 font-mono text-xs">docker compose up</code>), then
              refresh this page. You can still type below once the backend is up.
            </p>
          </div>
        ) : !ready ? (
          <Booting />
        ) : (
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/restaurant/:id" element={<RestaurantPage />} />
            <Route path="/cart" element={<CartPage />} />
            <Route path="/checkout" element={<CheckoutPage />} />
            <Route path="/offers" element={<OffersPage />} />
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="/tracking" element={<TrackingPage />} />
            <Route path="/tracking/:orderId" element={<TrackingPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        )}
      </main>
      <VoicePanel />
    </div>
  );
}

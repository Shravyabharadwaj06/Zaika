import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import { useApp } from "../state/AppContext";
import type { Offer } from "../types";
import { CheckIcon, TagIcon } from "./Icons";

function offerSummary(offer: Offer): string {
  return offer.discount_type === "percent"
    ? `${offer.value}% off up to ₹${offer.max_discount ?? ""}`.trim()
    : `Flat ₹${offer.value} off`;
}

export function CouponBox() {
  const { cart, bill, sessionId, location, applyOffer, removeOffer, cartBusy } = useApp();
  const [offers, setOffers] = useState<Offer[]>([]);
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);

  const restaurantId = cart?.restaurant_id ?? undefined;
  const applied = cart?.offer ?? null;
  const hasLines = Boolean(cart?.lines.length);

  useEffect(() => {
    if (!sessionId || !hasLines) {
      setOffers([]);
      return;
    }
    let cancelled = false;
    api
      .offers({
        city: location.city,
        session_id: sessionId,
        restaurant_id: restaurantId,
      })
      .then((result) => {
        if (!cancelled) setOffers(result.offers);
      })
      .catch(() => {
        if (!cancelled) setOffers([]);
      });
    return () => {
      cancelled = true;
    };
  }, [
    sessionId,
    hasLines,
    location.city,
    restaurantId,
    applied?.code,
    cart?.bill.subtotal,
    reloadKey,
  ]);

  if (!hasLines) return null;

  const quickOffers = offers
    .filter((offer) => offer.code !== applied?.code && offer.cart_eligible)
    .slice(0, 3);

  const handleApply = async (rawCode: string) => {
    const trimmed = rawCode.trim().toUpperCase();
    if (!trimmed) {
      setError("Enter a coupon code.");
      return;
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const updated = await applyOffer(trimmed);
      setCode("");
      setNotice(
        updated.bill.discount > 0
          ? `${updated.offer?.code ?? trimmed} applied — you saved ₹${Math.round(updated.bill.discount)}.`
          : `${trimmed} applied.`,
      );
      setReloadKey((value) => value + 1);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not apply that offer.");
    } finally {
      setBusy(false);
    }
  };

  const handleRemove = async () => {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await removeOffer();
      setNotice("Offer removed from your cart.");
      setReloadKey((value) => value + 1);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not remove the offer.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <section aria-label="Offers and coupons" className="rounded-2xl border border-slate-200 bg-white p-4 shadow-card">
      <div className="flex items-center justify-between gap-2">
        <h2 className="flex items-center gap-1.5 text-sm font-bold uppercase tracking-wide text-slate-500">
          <TagIcon width={16} height={16} className="text-swiggy" aria-hidden />
          Offers &amp; coupons
        </h2>
        <Link
          to="/offers"
          className="text-xs font-bold text-swiggy underline-offset-2 hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy"
        >
          View all offers
        </Link>
      </div>

      {applied ? (
        <div className="mt-3 rounded-2xl border border-emerald-200 bg-emerald-50 p-3.5">
          <div className="flex items-start justify-between gap-3">
            <div>
              <p className="inline-flex items-center gap-1.5 text-sm font-extrabold text-emerald-800">
                <CheckIcon width={15} height={15} aria-hidden /> {applied.code} applied
              </p>
              <p className="mt-0.5 text-xs font-medium text-emerald-700">
                {applied.title} · You saved ₹{Math.round(bill?.discount ?? 0)}
              </p>
            </div>
            <button
              type="button"
              disabled={busy || cartBusy}
              onClick={() => void handleRemove()}
              className="min-h-[36px] shrink-0 rounded-lg border border-emerald-300 bg-white px-3 text-xs font-bold text-emerald-800 transition hover:border-rose-300 hover:text-rose-700 disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy"
            >
              Remove
            </button>
          </div>
        </div>
      ) : (
        <form
          className="mt-3 flex gap-2"
          onSubmit={(event) => {
            event.preventDefault();
            void handleApply(code);
          }}
        >
          <label htmlFor="coupon-code" className="sr-only">
            Coupon code
          </label>
          <input
            id="coupon-code"
            value={code}
            onChange={(event) => {
              setCode(event.target.value.toUpperCase());
              setError(null);
            }}
            placeholder="Enter coupon code"
            autoComplete="off"
            className="h-11 min-w-0 flex-1 rounded-xl border border-[#d3d5df] px-3 text-sm font-semibold uppercase tracking-wide text-ink outline-none placeholder:font-normal placeholder:normal-case placeholder:tracking-normal placeholder:text-smoke focus:border-swiggy focus:ring-2 focus:ring-swiggy/15"
          />
          <button
            type="submit"
            disabled={busy || cartBusy || !code.trim()}
            className="h-11 shrink-0 rounded-xl bg-ink px-4 text-sm font-bold text-white transition hover:bg-swiggy disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
          >
            {busy ? "Applying…" : "Apply"}
          </button>
        </form>
      )}

      {quickOffers.length > 0 && !applied && (
        <div className="mt-3 space-y-2">
          <p className="text-xs font-semibold text-slate-500">Best offers for this cart</p>
          <div className="flex flex-wrap gap-2">
            {quickOffers.map((offer) => (
              <button
                key={offer.code}
                type="button"
                disabled={busy || cartBusy}
                onClick={() => void handleApply(offer.code)}
                className="group min-h-[40px] rounded-xl border border-dashed border-swiggy/50 bg-swiggy-light/60 px-3 text-left text-xs transition hover:border-swiggy hover:bg-swiggy-light disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy"
              >
                <span className="block font-extrabold text-swiggy-dark">{offer.code}</span>
                <span className="block font-medium text-slate-600">{offerSummary(offer)}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {notice && (
        <p role="status" className="mt-3 rounded-xl bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-700">
          {notice}
        </p>
      )}
      {error && (
        <p role="alert" className="mt-3 rounded-xl bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700">
          {error}
        </p>
      )}
    </section>
  );
}

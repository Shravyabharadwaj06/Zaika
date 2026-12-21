import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { TagIcon } from "../components/Icons";
import { api } from "../lib/api";
import { useApp } from "../state/AppContext";
import type { Offer, Restaurant } from "../types";

const ACCENTS: Record<string, { band: string; badge: string; code: string; button: string }> = {
  orange: {
    band: "from-[#ff5200] via-[#ff7a33] to-[#ffb38a]",
    badge: "bg-white/20 text-white",
    code: "border-swiggy/40 bg-swiggy-light text-swiggy-dark",
    button: "bg-swiggy hover:bg-swiggy-dark",
  },
  emerald: {
    band: "from-emerald-600 via-emerald-500 to-teal-400",
    badge: "bg-white/20 text-white",
    code: "border-emerald-200 bg-emerald-50 text-emerald-800",
    button: "bg-emerald-600 hover:bg-emerald-700",
  },
  amber: {
    band: "from-amber-600 via-amber-500 to-orange-400",
    badge: "bg-white/20 text-white",
    code: "border-amber-200 bg-amber-50 text-amber-800",
    button: "bg-amber-600 hover:bg-amber-700",
  },
  rose: {
    band: "from-rose-600 via-rose-500 to-pink-400",
    badge: "bg-white/20 text-white",
    code: "border-rose-200 bg-rose-50 text-rose-800",
    button: "bg-rose-600 hover:bg-rose-700",
  },
  violet: {
    band: "from-violet-600 via-purple-500 to-fuchsia-400",
    badge: "bg-white/20 text-white",
    code: "border-violet-200 bg-violet-50 text-violet-800",
    button: "bg-violet-600 hover:bg-violet-700",
  },
  sky: {
    band: "from-sky-600 via-sky-500 to-cyan-400",
    badge: "bg-white/20 text-white",
    code: "border-sky-200 bg-sky-50 text-sky-800",
    button: "bg-sky-600 hover:bg-sky-700",
  },
};

function summary(offer: Offer): string {
  if (offer.discount_type === "percent") {
    return `${offer.value}% OFF${offer.max_discount ? ` up to ₹${offer.max_discount}` : ""}`;
  }
  return `₹${offer.value} OFF`;
}

export function OffersPage() {
  const { cart, bill, sessionId, location, applyOffer, removeOffer, cartBusy } = useApp();
  const [offers, setOffers] = useState<Offer[]>([]);
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busyCode, setBusyCode] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  const applied = cart?.offer ?? null;
  const hasCart = Boolean(cart?.lines.length);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    Promise.all([
      api.offers({ city: location.city, session_id: sessionId ?? undefined }),
      api.restaurants({ city: location.city }),
    ])
      .then(([offerResult, restaurantResult]) => {
        if (cancelled) return;
        setOffers(offerResult.offers);
        setRestaurants(restaurantResult);
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Could not load offers.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [location.city, sessionId, applied?.code, cart?.bill.subtotal, reloadKey]);

  const restaurantNames = useMemo(() => {
    const map = new Map<string, string>();
    restaurants.forEach((restaurant) => map.set(restaurant.id, restaurant.name));
    return map;
  }, [restaurants]);

  const handleApply = async (offer: Offer) => {
    setBusyCode(offer.code);
    setError(null);
    setNotice(null);
    try {
      const updated = await applyOffer(offer.code);
      setNotice(
        `${offer.code} applied. You saved ₹${Math.round(updated.bill.discount)} — review it in your cart.`,
      );
      setReloadKey((value) => value + 1);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not apply that offer.");
    } finally {
      setBusyCode(null);
    }
  };

  const handleRemove = async () => {
    setBusyCode(applied?.code ?? "remove");
    setError(null);
    setNotice(null);
    try {
      await removeOffer();
      setNotice("Offer removed from your cart.");
      setReloadKey((value) => value + 1);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not remove the offer.");
    } finally {
      setBusyCode(null);
    }
  };

  return (
    <div className="mx-auto max-w-6xl px-4 pb-44 pt-6">
      <section className="overflow-hidden rounded-3xl bg-gradient-to-r from-[#ff5200] via-[#ff6a1f] to-[#ff9a62] px-5 py-7 text-white shadow-panel sm:px-8 sm:py-9">
        <div className="flex flex-wrap items-end justify-between gap-5">
          <div className="max-w-2xl">
            <p className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-xs font-bold uppercase tracking-widest">
              <TagIcon width={14} height={14} aria-hidden /> Zaika offers
            </p>
            <h1 className="mt-3 text-3xl font-extrabold tracking-tight sm:text-4xl">
              Offers for you in {location.city}
            </h1>
            <p className="mt-2 max-w-xl text-sm font-medium text-white/85 sm:text-base">
              Live coupons you can apply to your cart before checkout. Discounts are recalculated on the
              backend and appear as a separate line in your bill.
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5">
            <Link
              to="/"
              className="inline-flex min-h-[46px] items-center rounded-xl bg-white px-4 text-sm font-extrabold text-swiggy-dark transition hover:bg-orange-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
            >
              Browse restaurants
            </Link>
            {hasCart && (
              <Link
                to="/cart"
                className="inline-flex min-h-[46px] items-center rounded-xl border border-white/50 bg-white/10 px-4 text-sm font-extrabold text-white transition hover:bg-white/20 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
              >
                View cart · ₹{Math.round(bill?.total ?? 0)}
              </Link>
            )}
          </div>
        </div>
      </section>

      {applied && bill && bill.discount > 0 && (
        <div className="mt-5 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3.5">
          <p className="text-sm font-bold text-emerald-800">
            {applied.code} is applied to your cart
            {cart?.restaurant_name ? ` from ${cart.restaurant_name}` : ""} · You saved ₹
            {Math.round(bill.discount)}
          </p>
          <div className="flex flex-wrap items-center gap-2">
            <Link
              to="/cart"
              className="inline-flex min-h-[38px] items-center rounded-lg bg-emerald-700 px-3.5 text-xs font-bold text-white transition hover:bg-emerald-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-700"
            >
              Review cart
            </Link>
            <button
              type="button"
              disabled={Boolean(busyCode)}
              onClick={() => void handleRemove()}
              className="min-h-[38px] rounded-lg border border-emerald-300 bg-white px-3.5 text-xs font-bold text-emerald-800 transition hover:border-rose-300 hover:text-rose-700 disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-emerald-700"
            >
              Remove offer
            </button>
          </div>
        </div>
      )}

      {notice && !applied && (
        <p role="status" className="mt-5 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-semibold text-emerald-800">
          {notice}
        </p>
      )}
      {error && (
        <p role="alert" className="mt-5 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-semibold text-rose-700">
          {error}
        </p>
      )}

      {loading ? (
        <div className="mt-6 grid gap-5 md:grid-cols-2" aria-busy="true" aria-label="Loading offers">
          {[0, 1, 2, 3].map((item) => (
            <div key={item} className="h-64 animate-pulse rounded-3xl bg-slate-100" />
          ))}
        </div>
      ) : offers.length === 0 ? (
        <div className="mt-6 rounded-3xl border border-dashed border-orange-200 bg-white px-6 py-14 text-center">
          <span className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-orange-50 text-swiggy" aria-hidden>
            <TagIcon width={26} height={26} />
          </span>
          <h2 className="mt-3 text-xl font-extrabold text-slate-900">No live offers in {location.city} right now</h2>
          <p className="mt-1 text-sm text-slate-500">
            Explore another city from the location picker, or come back soon for fresh deals.
          </p>
        </div>
      ) : (
        <div className="mt-6 grid gap-5 md:grid-cols-2">
          {offers.map((offer) => {
            const accent = ACCENTS[offer.accent] ?? ACCENTS.orange;
            const isApplied = applied?.code === offer.code;
            const eligible = offer.cart_eligible === true;
            const names = (offer.eligible_restaurant_ids ?? [])
              .map((id) => restaurantNames.get(id))
              .filter((name): name is string => Boolean(name));
            const cardBusy = busyCode === offer.code;
            return (
              <article key={offer.code} className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-card">
                <div className={`bg-gradient-to-r ${accent.band} px-5 py-4 text-white`}>
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <span className={`inline-flex rounded-full px-2.5 py-1 text-[10px] font-extrabold uppercase tracking-widest ${accent.badge}`}>
                        {offer.badge || "Limited offer"}
                      </span>
                      <h2 className="mt-2 text-2xl font-extrabold tracking-tight">{summary(offer)}</h2>
                      <p className="mt-0.5 text-sm font-medium text-white/90">{offer.subtitle}</p>
                    </div>
                    <span className="shrink-0 rounded-2xl bg-white/15 px-3 py-2 text-center text-xs font-bold leading-tight backdrop-blur-sm">
                      Min
                      <span className="mt-0.5 block text-base font-extrabold">₹{Math.round(offer.min_order)}</span>
                    </span>
                  </div>
                </div>
                <div className="space-y-3 p-5">
                  <p className="text-sm leading-relaxed text-slate-600">{offer.description}</p>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className={`rounded-xl border border-dashed px-3 py-1.5 font-mono text-sm font-extrabold tracking-wider ${accent.code}`}>
                      {offer.code}
                    </span>
                    <span className="text-xs font-medium text-slate-500">
                      Valid at {names.length} kitchen{names.length === 1 ? "" : "s"} in {location.city}
                    </span>
                  </div>

                  {isApplied ? (
                    <div className="flex flex-wrap items-center gap-2 rounded-2xl bg-emerald-50 px-3.5 py-3 text-sm font-bold text-emerald-800">
                      Applied to your cart — saving ₹{Math.round(bill?.discount ?? 0)}
                      <Link to="/cart" className="ml-auto text-xs font-extrabold text-emerald-900 underline underline-offset-2">
                        View cart
                      </Link>
                    </div>
                  ) : hasCart ? (
                    <button
                      type="button"
                      disabled={!eligible || cardBusy || cartBusy}
                      onClick={() => void handleApply(offer)}
                      className={`inline-flex min-h-[46px] w-full items-center justify-center rounded-xl px-4 text-sm font-extrabold text-white transition disabled:cursor-not-allowed disabled:bg-slate-200 disabled:text-slate-500 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy ${accent.button}`}
                    >
                      {cardBusy ? "Applying…" : eligible ? "Apply to cart" : "Not eligible for this cart"}
                    </button>
                  ) : (
                    <Link
                      to="/"
                      className={`inline-flex min-h-[46px] w-full items-center justify-center rounded-xl px-4 text-sm font-extrabold text-white transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy ${accent.button}`}
                    >
                      Add items to use this offer
                    </Link>
                  )}

                  {hasCart && !isApplied && offer.reason && (
                    <p className="rounded-xl bg-slate-50 px-3 py-2 text-xs font-medium text-slate-600">{offer.reason}</p>
                  )}

                  <details className="rounded-xl border border-slate-100 bg-slate-50/70 px-3.5 py-2.5 text-xs text-slate-600">
                    <summary className="cursor-pointer font-bold text-slate-700">Offer details</summary>
                    <p className="mt-2 leading-relaxed">{offer.terms || offer.description}</p>
                    {names.length > 0 && (
                      <p className="mt-1.5 leading-relaxed">
                        Eligible kitchens: {names.slice(0, 6).join(", ")}
                        {names.length > 6 ? ` and ${names.length - 6} more` : ""}.
                      </p>
                    )}
                  </details>
                </div>
              </article>
            );
          })}
        </div>
      )}

      <p className="mt-8 rounded-2xl bg-orange-50 px-4 py-3 text-xs leading-relaxed text-orange-900">
        Only one offer can be applied per order. Offers are validated against your restaurant, cuisine, city
        and item total on the backend before the discount is applied. The discount is shown before you confirm
        payment.
      </p>
    </div>
  );
}

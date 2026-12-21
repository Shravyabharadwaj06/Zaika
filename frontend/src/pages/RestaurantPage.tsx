import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { api } from "../lib/api";
import { useApp } from "../state/AppContext";
import type { MenuItem, RestaurantWithMenu } from "../types";
import { CheckIcon, ChevronIcon, ClockIcon, MicIcon, StarIcon, UtensilsIcon } from "../components/Icons";
import { restaurantImage } from "../components/RestaurantCard";

function VegMark({ veg }: { veg: boolean }) {
  return (
    <span
      className={`inline-flex h-5 w-5 shrink-0 items-center justify-center rounded border-2 ${
        veg ? "border-veg text-veg" : "border-nonveg text-nonveg"
      }`}
      title={veg ? "Vegetarian" : "Non-vegetarian"}
      aria-label={veg ? "Vegetarian" : "Non-vegetarian"}
      role="img"
    >
      <span className="h-2.5 w-2.5 rounded-full bg-current" />
    </span>
  );
}

export function RestaurantPage() {
  const { id = "" } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const routeState = (location.state ?? {}) as { highlightItemId?: string | null };
  const { cart, addToCart, updateQuantity, cartBusy, highlight, clearHighlight } = useApp();

  const [restaurant, setRestaurant] = useState<RestaurantWithMenu | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [justAdded, setJustAdded] = useState<string | null>(null);
  const itemRefs = useRef<Record<string, HTMLDivElement | null>>({});
  const scrolledFor = useRef<string | null>(null);

  const highlightedItemId =
    highlight?.target === "options" && highlight.item_id ? highlight.item_id : routeState.highlightItemId ?? null;

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    scrolledFor.current = null;
    api
      .restaurant(id)
      .then((result) => {
        if (!cancelled) setRestaurant(result);
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Could not load restaurant");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [id]);

  useEffect(() => {
    if (!highlightedItemId || scrolledFor.current === highlightedItemId) return;
    const node = itemRefs.current[highlightedItemId];
    if (node) {
      scrolledFor.current = highlightedItemId;
      node.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }, [highlightedItemId, restaurant]);

  // clear a voice highlight after a few seconds so the phone screen settles
  useEffect(() => {
    if (!highlight) return;
    const timer = window.setTimeout(() => clearHighlight(), 6000);
    return () => window.clearTimeout(timer);
  }, [highlight, clearHighlight]);

  const grouped = useMemo(() => {
    const groups: { category: string; items: MenuItem[] }[] = [];
    for (const item of restaurant?.menu ?? []) {
      const last = groups[groups.length - 1];
      if (last && last.category === item.category) last.items.push(item);
      else groups.push({ category: item.category, items: [item] });
    }
    return groups;
  }, [restaurant]);

  const quantityOf = (itemId: string) => cart?.lines.find((line) => line.item_id === itemId)?.quantity ?? 0;
  const count = cart?.item_count ?? 0;
  const total = Math.round(cart?.bill.total ?? 0);

  const handleAdd = async (item: MenuItem) => {
    await addToCart(item.id, 1);
    setJustAdded(item.id);
    window.setTimeout(() => setJustAdded((current) => (current === item.id ? null : current)), 1200);
  };

  if (loading) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-8" aria-busy="true">
        <div className="h-44 animate-pulse rounded-3xl bg-slate-200/70" />
        <div className="mt-5 space-y-3">
          {[0, 1, 2, 3].map((row) => (
            <div key={row} className="h-24 animate-pulse rounded-2xl bg-slate-200/60" />
          ))}
        </div>
      </div>
    );
  }

  if (error || !restaurant) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-14 text-center">
        <span className="mx-auto flex h-16 w-16 items-center justify-center rounded-3xl bg-orange-50 text-swiggy" aria-hidden>
          <UtensilsIcon width={30} height={30} />
        </span>
        <h1 className="mt-3 text-xl font-extrabold text-slate-900">Restaurant not available</h1>
        <p className="mt-1 text-sm text-slate-500">{error ?? "We could not find that restaurant."}</p>
        <Link
          to="/"
          className="mt-5 inline-flex min-h-[48px] items-center rounded-full bg-swiggy px-6 font-bold text-white hover:bg-swiggy-dark focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
        >
          Back to restaurants
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl px-4 pb-44 pt-5">
      <button
        type="button"
        onClick={() => navigate(-1)}
        className="mb-3 inline-flex min-h-[44px] items-center gap-1 rounded-full px-3 text-sm font-semibold text-slate-600 hover:bg-slate-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy"
      >
        <ChevronIcon width={18} height={18} className="rotate-90" /> Back
      </button>

      <section className="overflow-hidden rounded-3xl border border-orange-100 bg-white shadow-card">
        <div className="relative h-36 overflow-hidden bg-mist sm:h-44">
          <img
            src={restaurantImage(restaurant)}
            alt=""
            loading="eager"
            decoding="async"
            className="h-full w-full object-cover"
          />
          <span className="absolute inset-0 bg-gradient-to-t from-black/25 via-transparent to-transparent" aria-hidden />
          <span className="absolute right-4 top-4 flex items-center gap-1 rounded-xl bg-emerald-600 px-2 py-1 text-sm font-extrabold text-white shadow">
            <StarIcon width={14} height={14} /> {restaurant.rating.toFixed(1)}
          </span>
        </div>
        <div className="p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h1 className="text-2xl font-extrabold tracking-tight text-slate-900">{restaurant.name}</h1>
              <p className="mt-1 text-sm text-slate-500">
                {restaurant.cuisines.join(" · ")} · {restaurant.area}, {restaurant.city}
              </p>
              <p className="mt-1 text-xs text-slate-400">
                {restaurant.rating_count.toLocaleString("en-IN")} ratings · ₹{restaurant.cost_for_two} for two
              </p>
            </div>
            <div className="rounded-2xl bg-swiggy-light px-4 py-2 text-center">
              <p className="flex items-center justify-center gap-1.5 text-lg font-extrabold text-swiggy-dark">
                <ClockIcon width={17} height={17} aria-hidden /> {restaurant.delivery_time_min} min
              </p>
              <p className="text-[11px] font-medium text-slate-500">delivery time</p>
            </div>
          </div>
          {restaurant.veg_only && (
            <p className="mt-3 inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-bold text-veg">
              ● Pure vegetarian kitchen
            </p>
          )}
          <p className="mt-3 flex items-start gap-2 rounded-2xl bg-slate-50 px-3.5 py-2 text-sm text-slate-600">
            <MicIcon width={16} height={16} className="mt-0.5 shrink-0" aria-hidden />
            <span>Ask Zaika about this menu: “what is good here?” or “add two masala dosa”.</span>
          </p>
        </div>
      </section>

      <div className="mt-6 space-y-7">
        {grouped.map((group) => (
          <section key={group.category} aria-label={`${group.category} menu`}>
            <h2 className="mb-3 flex items-center gap-2 text-lg font-extrabold text-slate-900">
              {group.category}
              <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-500">
                {group.items.length}
              </span>
            </h2>
            <div className="grid gap-3 sm:grid-cols-2">
              {group.items.map((item) => {
                const quantity = quantityOf(item.id);
                const isHighlighted = highlightedItemId === item.id;
                return (
                  <div
                    key={item.id}
                    ref={(node) => {
                      itemRefs.current[item.id] = node;
                    }}
                    className={`flex flex-col gap-2 rounded-2xl border bg-white p-4 shadow-card transition ${
                      isHighlighted
                        ? "border-swiggy ring-4 ring-swiggy/25"
                        : "border-slate-200 hover:border-orange-200"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-start gap-2">
                        <VegMark veg={item.veg} />
                        <div>
                          <h3 className="text-[15px] font-bold leading-snug text-slate-900">{item.name}</h3>
                          <p className="mt-0.5 text-sm font-bold text-slate-700">₹{Math.round(item.price)}</p>
                        </div>
                      </div>
                      <div className="flex flex-wrap justify-end gap-1">
                        {item.tags.includes("bestseller") && (
                          <span className="rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-amber-700">
                            Bestseller
                          </span>
                        )}
                        {item.spicy && (
                          <span className="rounded-full bg-rose-50 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-rose-600">
                            Spicy
                          </span>
                        )}
                      </div>
                    </div>
                    <p className="text-sm leading-snug text-slate-500">{item.description}</p>
                    <div className="mt-auto flex items-center justify-end pt-1">
                      {quantity > 0 ? (
                        <div
                          className="flex items-center gap-1 rounded-xl border-2 border-swiggy bg-swiggy text-white"
                          role="group"
                          aria-label={`Quantity of ${item.name}`}
                        >
                          <button
                            type="button"
                            disabled={cartBusy}
                            onClick={() => void updateQuantity(item.id, quantity - 1)}
                            aria-label={`Remove one ${item.name}`}
                            className="flex h-11 w-11 items-center justify-center rounded-l-lg text-xl font-extrabold hover:bg-swiggy-dark disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-white"
                          >
                            −
                          </button>
                          <span className="min-w-7 text-center text-base font-extrabold tabular-nums" aria-live="polite">
                            {quantity}
                          </span>
                          <button
                            type="button"
                            disabled={cartBusy}
                            onClick={() => void updateQuantity(item.id, quantity + 1)}
                            aria-label={`Add one more ${item.name}`}
                            className="flex h-11 w-11 items-center justify-center rounded-r-lg text-xl font-extrabold hover:bg-swiggy-dark disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-white"
                          >
                            +
                          </button>
                        </div>
                      ) : (
                        <button
                          type="button"
                          disabled={cartBusy || !item.in_stock}
                          onClick={() => void handleAdd(item)}
                          aria-label={`Add ${item.name} to cart`}
                          className="inline-flex min-h-[44px] min-w-[104px] items-center justify-center gap-1 rounded-xl border-2 border-swiggy bg-white px-4 text-sm font-extrabold text-swiggy transition hover:bg-swiggy hover:text-white disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
                        >
                          {justAdded === item.id ? (
                            <>
                              <CheckIcon width={15} height={15} /> Added
                            </>
                          ) : (
                            "ADD"
                          )}
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </section>
        ))}
      </div>

      {count > 0 && (
        <div className="fixed bottom-3 left-3 right-3 z-30 sm:bottom-6 sm:left-6 sm:right-[440px] sm:mx-auto sm:max-w-xl">
          <Link
            to="/cart"
            className="flex min-h-[56px] items-center justify-between gap-3 rounded-2xl bg-swiggy px-5 text-white shadow-panel transition hover:bg-swiggy-dark focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
            aria-label={`View cart, ${count} items, total ${total} rupees`}
          >
            <span className="text-sm font-semibold">
              {count} item{count === 1 ? "" : "s"} · ₹{total}
            </span>
            <span className="text-base font-extrabold">View Cart →</span>
          </Link>
        </div>
      )}
    </div>
  );
}

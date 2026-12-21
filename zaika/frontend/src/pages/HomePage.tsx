import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { RestaurantCard } from "../components/RestaurantCard";
import { api } from "../lib/api";
import { useApp } from "../state/AppContext";
import type { Category, Restaurant } from "../types";
import { SearchIcon } from "../components/Icons";

const VOICE_EXAMPLES = [
  "idli under 100",
  "show me biryani",
  "masala dosa",
  "veg thali",
];

export function HomePage() {
  const [params, setParams] = useSearchParams();
  const query = params.get("q") ?? "";
  const cuisine = params.get("cuisine") ?? "";

  const { options, addToCart, cartBusy, lastTurn, sendTurn, voiceState, highlight } = useApp();
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [added, setAdded] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    api
      .categories()
      .then((result) => {
        if (!cancelled) setCategories(result.categories);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    api
      .restaurants({ q: query || undefined, cuisine: cuisine || undefined })
      .then((result) => {
        if (!cancelled) setRestaurants(result);
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Could not load restaurants");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [query, cuisine]);

  const selectCuisine = (name: string) => {
    const next = new URLSearchParams(params);
    if (!name || name === cuisine) next.delete("cuisine");
    else next.set("cuisine", name);
    setParams(next, { replace: false });
  };

  const clearSearch = () => {
    const next = new URLSearchParams(params);
    next.delete("q");
    setParams(next, { replace: false });
  };

  const optionsTitle = useMemo(() => {
    if (lastTurn?.ask === "select_option") return "Zaika found these for you — say “first”, “second” or tap Add";
    if (lastTurn?.ask === "quantity") return "Pick a quantity — say “2” or add it below";
    return "Zaika found these for you";
  }, [lastTurn]);

  const handleAdd = async (itemId: string) => {
    await addToCart(itemId, 1);
    setAdded(itemId);
    window.setTimeout(() => setAdded((current) => (current === itemId ? null : current)), 1500);
  };

  return (
    <div className="mx-auto max-w-6xl px-4 pb-40 pt-5">
      {/* voice banner */}
      <section className="mb-5 overflow-hidden rounded-3xl bg-gradient-to-r from-swiggy via-orange-500 to-amber-400 p-5 text-white shadow-card sm:p-6">
        <p className="text-xs font-bold uppercase tracking-widest text-white/80">Voice-first food ordering</p>
        <h1 className="mt-1 text-2xl font-extrabold leading-tight sm:text-3xl">
          Don&apos;t navigate. Just speak.
        </h1>
        <p className="mt-1 max-w-2xl text-sm text-white/90 sm:text-base">
          Tap the mic and talk in English, हिंदी or ಕನ್ನಡ. Zaika finds dishes for your budget, reads the full
          bill aloud and places the order only after you say yes.
        </p>
        <div className="mt-3 flex flex-wrap gap-2">
          {VOICE_EXAMPLES.map((example) => (
            <button
              key={example}
              type="button"
              onClick={() => void sendTurn({ text: example })}
              disabled={voiceState !== "idle"}
              className="min-h-[40px] rounded-full bg-white/20 px-3.5 text-sm font-semibold text-white ring-1 ring-white/40 backdrop-blur transition hover:bg-white hover:text-swiggy-dark disabled:opacity-60 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
              aria-label={`Ask Zaika: ${example}`}
            >
              🎙 “{example}”
            </button>
          ))}
        </div>
      </section>

      {/* assistant options */}
      {options.length > 0 && (
        <section
          aria-label="Dishes suggested by the voice assistant"
          className="mb-6 rounded-3xl border-2 border-swiggy/40 bg-swiggy-light/60 p-4"
        >
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-bold text-slate-900">🎙 {optionsTitle}</h2>
            <span className="text-xs font-medium text-slate-500">Prices include every charge at checkout</span>
          </div>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {options.map((option, index) => (
              <article
                key={option.item.id}
                className="flex flex-col gap-2 rounded-2xl border border-orange-100 bg-white p-3.5 shadow-card"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="text-xs font-bold uppercase tracking-wide text-swiggy">Option {index + 1}</p>
                    <h3 className="text-[15px] font-bold leading-snug text-slate-900">{option.item.name}</h3>
                    <Link
                      to={`/restaurant/${option.restaurant.id}`}
                      className="text-xs font-medium text-slate-500 underline-offset-2 hover:text-swiggy hover:underline"
                    >
                      {option.restaurant.name} · {option.restaurant.area}
                    </Link>
                  </div>
                  <span
                    className={`mt-1 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded border-2 ${
                      option.item.veg ? "border-veg text-veg" : "border-nonveg text-nonveg"
                    }`}
                    title={option.item.veg ? "Vegetarian" : "Non-vegetarian"}
                  >
                    <span className="h-2.5 w-2.5 rounded-full bg-current" />
                  </span>
                </div>
                <p className="line-clamp-2 text-xs text-slate-500">{option.item.description}</p>
                <div className="mt-auto flex items-center justify-between gap-2">
                  <span className="text-base font-extrabold text-slate-900">₹{Math.round(option.item.price)}</span>
                  <button
                    type="button"
                    disabled={cartBusy}
                    onClick={() => void handleAdd(option.item.id)}
                    className="min-h-[44px] rounded-xl border-2 border-swiggy px-4 text-sm font-bold text-swiggy transition hover:bg-swiggy hover:text-white disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
                  >
                    {added === option.item.id ? "Added ✓" : "Add"}
                  </button>
                </div>
              </article>
            ))}
          </div>
        </section>
      )}

      {/* categories */}
      <section aria-label="Cuisine categories" className="mb-5">
        <div className="no-scrollbar -mx-4 flex gap-2 overflow-x-auto px-4 pb-1">
          <button
            type="button"
            onClick={() => selectCuisine("")}
            aria-pressed={cuisine === ""}
            className={`min-h-[48px] shrink-0 rounded-full px-4 text-sm font-semibold transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy ${
              cuisine === ""
                ? "bg-slate-900 text-white"
                : "border border-slate-200 bg-white text-slate-700 hover:border-swiggy hover:text-swiggy"
            }`}
          >
            All
          </button>
          {categories.slice(0, 12).map((category) => (
            <button
              key={category.name}
              type="button"
              onClick={() => selectCuisine(category.name)}
              aria-pressed={cuisine === category.name}
              className={`min-h-[48px] shrink-0 rounded-full px-4 text-sm font-semibold transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy ${
                cuisine === category.name
                  ? "bg-swiggy text-white"
                  : "border border-orange-200 bg-white text-slate-700 hover:border-swiggy hover:text-swiggy"
              }`}
            >
              {category.name}
            </button>
          ))}
        </div>
      </section>

      {/* active filters */}
      {(query || cuisine) && (
        <div className="mb-4 flex flex-wrap items-center gap-2 text-sm">
          <span className="text-slate-500">Showing</span>
          {query && (
            <button
              type="button"
              onClick={clearSearch}
              className="inline-flex min-h-[36px] items-center gap-1.5 rounded-full bg-slate-900 px-3 font-semibold text-white"
            >
              “{query}” <span aria-hidden>✕</span>
              <span className="sr-only">Clear search</span>
            </button>
          )}
          {cuisine && (
            <button
              type="button"
              onClick={() => selectCuisine(cuisine)}
              className="inline-flex min-h-[36px] items-center gap-1.5 rounded-full bg-swiggy px-3 font-semibold text-white"
            >
              {cuisine} <span aria-hidden>✕</span>
              <span className="sr-only">Clear cuisine filter</span>
            </button>
          )}
          <span className="text-slate-500">
            · {restaurants.length} restaurant{restaurants.length === 1 ? "" : "s"}
          </span>
        </div>
      )}

      {/* restaurant list */}
      <section aria-label="Restaurants">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-lg font-extrabold text-slate-900">Restaurants near you</h2>
          <span className="text-xs font-medium text-slate-500">Bengaluru</span>
        </div>

        {loading && (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3" aria-busy="true" aria-label="Loading restaurants">
            {[0, 1, 2, 3, 4, 5].map((item) => (
              <div key={item} className="h-64 animate-pulse rounded-3xl bg-slate-200/70" />
            ))}
          </div>
        )}

        {!loading && error && (
          <div className="rounded-3xl border border-rose-200 bg-rose-50 p-6 text-center">
            <p className="font-semibold text-rose-700">{error}</p>
            <p className="mt-1 text-sm text-rose-600">Make sure the backend is running on port 8000, then refresh.</p>
          </div>
        )}

        {!loading && !error && restaurants.length === 0 && (
          <div className="rounded-3xl border border-dashed border-orange-200 bg-white p-10 text-center">
            <p className="text-4xl" aria-hidden>
              🔍
            </p>
            <p className="mt-2 font-bold text-slate-800">No restaurants matched that search</p>
            <p className="mt-1 text-sm text-slate-500">
              Try a dish like “dosa” or clear the filters. Or just ask the mic.
            </p>
            <button
              type="button"
              onClick={() => setParams(new URLSearchParams())}
              className="mt-4 min-h-[48px] rounded-full bg-swiggy px-5 font-bold text-white hover:bg-swiggy-dark focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
            >
              Show all restaurants
            </button>
          </div>
        )}

        {!loading && !error && restaurants.length > 0 && (
          <div
            className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3"
            data-highlighted={highlight?.target === "options" ? "true" : "false"}
          >
            {restaurants.map((restaurant) => (
              <RestaurantCard key={restaurant.id} restaurant={restaurant} />
            ))}
          </div>
        )}
      </section>

      {query && (
        <p className="mt-6 flex items-center justify-center gap-2 text-sm text-slate-500">
          <SearchIcon width={16} height={16} /> Searching restaurants and menus for “{query}”
        </p>
      )}
    </div>
  );
}

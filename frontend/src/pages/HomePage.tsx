import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { RestaurantCard, TopChainCard } from "../components/RestaurantCard";
import { ChevronIcon, MicIcon, SearchIcon } from "../components/Icons";
import { api } from "../lib/api";
import { useApp } from "../state/AppContext";
import type { Category, Restaurant } from "../types";

const VOICE_EXAMPLES = ["idli under 100", "show me biryani", "masala dosa", "veg thali"];

/** Category name -> local food photo in public/food (see CREDITS.md). */
const CATEGORY_PHOTOS: [RegExp, string][] = [
  [/south indian/i, "south-indian"],
  [/home style/i, "home-style"],
  [/north indian/i, "north-indian"],
  [/dessert/i, "desserts"],
  [/fast food/i, "fast-food"],
  [/asian/i, "asian"],
  [/bakery/i, "bakery"],
  [/beverage/i, "beverages"],
  [/biryani/i, "biryani"],
  [/breakfast/i, "breakfast"],
  [/chinese/i, "chinese"],
  [/coastal/i, "coastal"],
  [/italian/i, "italian"],
  [/juice/i, "juices"],
  [/meals/i, "meals"],
  [/mughlai/i, "mughlai"],
  [/pizza/i, "pizza"],
  [/punjabi/i, "punjabi"],
  [/roll/i, "rolls"],
  [/seafood/i, "seafood"],
  [/snack/i, "snacks"],
  [/street food/i, "street-food"],
  [/thali/i, "thali"],
  [/tiffin/i, "tiffin"],
  [/udupi/i, "udupi"],
];

const CATEGORY_EMOJI: [RegExp, string][] = [
  [/biryani/i, "🍛"],
  [/pizza|italian/i, "🍕"],
  [/fast food/i, "🍔"],
  [/chinese|asian/i, "🍜"],
  [/north indian|punjabi|mughlai/i, "🍲"],
  [/south indian|udupi/i, "🥘"],
  [/roll/i, "🌯"],
  [/dessert|bakery/i, "🍰"],
  [/beverage|juice/i, "🥤"],
  [/breakfast|tiffin/i, "🥞"],
  [/snack/i, "🍟"],
  [/home style|meals|thali/i, "🍱"],
  [/street food/i, "🌮"],
  [/seafood|coastal/i, "🦐"],
];

type SortKey = "relevance" | "rating" | "delivery" | "cost";
type CostBand = "all" | "under300" | "300to600";

const SORT_LABELS: Record<SortKey, string> = {
  relevance: "Relevance",
  rating: "Rating: High to Low",
  delivery: "Delivery Time",
  cost: "Cost: Low to High",
};

function categorySlug(name: string): string | null {
  for (const [pattern, slug] of CATEGORY_PHOTOS) if (pattern.test(name)) return slug;
  return null;
}

function categoryEmoji(name: string): string {
  for (const [pattern, emoji] of CATEGORY_EMOJI) if (pattern.test(name)) return emoji;
  return "🍽️";
}

/** Round food-photo thumbnail for "What's on your mind?" with graceful fallback. */
function CategoryThumb({
  name,
  active,
  onClick,
}: {
  name: string;
  active: boolean;
  onClick: () => void;
}) {
  const [failed, setFailed] = useState(false);
  const slug = categorySlug(name);
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      className="group flex w-[100px] shrink-0 flex-col items-center gap-2.5 focus-visible:outline-none lg:w-[122px]"
    >
      <span
        className={`relative flex h-[92px] w-[92px] items-center justify-center overflow-hidden rounded-full bg-mist shadow-photo ring-1 ring-black/5 transition duration-200 group-hover:scale-[1.03] group-hover:shadow-[0_10px_24px_rgba(2,6,12,0.2)] group-focus-visible:outline group-focus-visible:outline-2 group-focus-visible:outline-offset-4 group-focus-visible:outline-swiggy lg:h-[118px] lg:w-[118px] ${
          active ? "ring-4 ring-swiggy ring-offset-2 ring-offset-white" : ""
        }`}
      >
        {slug && !failed ? (
          <img
            src={`/food/c-${slug}.jpg`}
            alt=""
            loading="lazy"
            decoding="async"
            onError={() => setFailed(true)}
            className="h-full w-full object-cover"
          />
        ) : (
          <span className="text-4xl" aria-hidden>
            {categoryEmoji(name)}
          </span>
        )}
      </span>
      <span
        className={`w-full truncate text-center text-[14px] leading-tight transition lg:text-[16px] ${
          active ? "font-semibold text-ink" : "font-medium text-smoke group-hover:text-ink"
        }`}
      >
        {name}
      </span>
    </button>
  );
}

function ScrollArrows({
  label,
  onScroll,
}: {
  label: string;
  onScroll: (direction: 1 | -1) => void;
}) {
  const buttonClass =
    "flex h-9 w-9 items-center justify-center rounded-full bg-mist text-ink transition hover:bg-[#e2e5ea] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy";
  return (
    <div className="hidden shrink-0 items-center gap-3 md:flex">
      <button type="button" aria-label={`Scroll ${label} left`} onClick={() => onScroll(-1)} className={buttonClass}>
        <ChevronIcon width={18} height={18} strokeWidth={2.4} className="rotate-90" aria-hidden />
      </button>
      <button type="button" aria-label={`Scroll ${label} right`} onClick={() => onScroll(1)} className={buttonClass}>
        <ChevronIcon width={18} height={18} strokeWidth={2.4} className="-rotate-90" aria-hidden />
      </button>
    </div>
  );
}

export function HomePage() {
  const [params, setParams] = useSearchParams();
  const query = params.get("q") ?? "";
  const cuisine = params.get("cuisine") ?? "";
  const offersOnly = params.get("offers") === "1";

  const { user, options, addToCart, cartBusy, lastTurn, sendTurn, voiceState, highlight } = useApp();
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [added, setAdded] = useState<string | null>(null);

  const [sort, setSort] = useState<SortKey>("relevance");
  const [fastDelivery, setFastDelivery] = useState(false);
  const [topRated, setTopRated] = useState(false);
  const [pureVeg, setPureVeg] = useState(false);
  const [bestseller, setBestseller] = useState(false);
  const [costBand, setCostBand] = useState<CostBand>("all");

  const categoriesRef = useRef<HTMLDivElement>(null);
  const chainsRef = useRef<HTMLDivElement>(null);

  const firstName = user?.name?.trim().split(/\s+/)[0] || "There";

  useEffect(() => {
    if (offersOnly) setBestseller(true);
  }, [offersOnly]);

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

  const topChains = useMemo(
    () => [...restaurants].sort((a, b) => b.rating_count - a.rating_count).slice(0, 6),
    [restaurants],
  );

  const visibleRestaurants = useMemo(() => {
    let list = [...restaurants];
    if (fastDelivery) list = list.filter((restaurant) => restaurant.delivery_time_min <= 25);
    if (topRated) list = list.filter((restaurant) => restaurant.rating >= 4.0);
    if (pureVeg) list = list.filter((restaurant) => restaurant.veg_only);
    if (bestseller) list = list.filter((restaurant) => restaurant.tags.includes("bestseller"));
    if (costBand === "under300") list = list.filter((restaurant) => restaurant.cost_for_two < 300);
    if (costBand === "300to600") list = list.filter((restaurant) => restaurant.cost_for_two >= 300);

    if (sort === "rating") list.sort((a, b) => b.rating - a.rating || b.rating_count - a.rating_count);
    else if (sort === "delivery") list.sort((a, b) => a.delivery_time_min - b.delivery_time_min);
    else if (sort === "cost") list.sort((a, b) => a.cost_for_two - b.cost_for_two);

    return list;
  }, [restaurants, fastDelivery, topRated, pureVeg, bestseller, costBand, sort]);

  const activeFilterCount =
    Number(fastDelivery) + Number(topRated) + Number(pureVeg) + Number(bestseller) + Number(costBand !== "all");

  const clearFilters = () => {
    setFastDelivery(false);
    setTopRated(false);
    setPureVeg(false);
    setBestseller(false);
    setCostBand("all");
    setSort("relevance");
    if (offersOnly) {
      const next = new URLSearchParams(params);
      next.delete("offers");
      setParams(next, { replace: false });
    }
  };

  const toggleBestseller = () => {
    setBestseller((value) => !value);
    if (offersOnly) {
      const next = new URLSearchParams(params);
      next.delete("offers");
      setParams(next, { replace: false });
    }
  };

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

  const scrollRow = (ref: React.RefObject<HTMLDivElement | null>, direction: 1 | -1) => {
    const el = ref.current;
    if (!el) return;
    el.scrollBy({ left: direction * Math.max(280, el.clientWidth * 0.7), behavior: "smooth" });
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

  const filterChip = (
    label: string,
    active: boolean,
    onClick: () => void,
    key?: string,
    clearTone = false,
  ) => (
    <button
      key={key ?? label}
      type="button"
      onClick={onClick}
      aria-pressed={active}
      className={`inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border px-3.5 text-[14px] shadow-chip transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy ${
        active
          ? "border-ink bg-ink font-semibold text-white"
          : clearTone
            ? "border-swiggy/50 bg-swiggy-light font-semibold text-swiggy-dark hover:border-swiggy"
            : "border-[#d3d5df] bg-white font-medium text-ink/90 hover:border-ink/40"
      }`}
    >
      {label}
      {active && <span aria-hidden>✕</span>}
    </button>
  );

  const showTopChains = !query && !cuisine && !loading && !error && topChains.length > 0;

  return (
    <div className="bg-white">
      {/* compact voice strip */}
      <div className="border-b border-[#ffe3d6] bg-[#fff7f3]">
        <div className="mx-auto flex max-w-[1240px] flex-wrap items-center gap-x-3 gap-y-2 px-4 py-2.5 lg:px-6">
          <span className="flex items-center gap-1.5 text-sm font-bold text-swiggy-dark">
            <MicIcon width={17} height={17} aria-hidden />
            Order by voice
          </span>
          <span className="hidden text-sm text-smoke md:inline">Tap the mic and say</span>
          <div className="flex w-full flex-wrap items-center gap-1.5 sm:w-auto">
            {VOICE_EXAMPLES.map((example) => (
              <button
                key={example}
                type="button"
                onClick={() => void sendTurn({ text: example })}
                disabled={voiceState !== "idle"}
                className="min-h-[32px] rounded-full border border-[#ffd2bd] bg-white px-2.5 text-[13px] font-medium text-ink/90 transition hover:border-swiggy hover:text-swiggy disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
                aria-label={`Ask Zaika: ${example}`}
              >
                “{example}”
              </button>
            ))}
          </div>
          <span className="ml-auto hidden text-xs font-medium text-smoke lg:inline">English · हिंदी · ಕನ್ನಡ</span>
        </div>
      </div>

      <div className="mx-auto max-w-[1240px] px-4 lg:px-6">
        {/* assistant options */}
        {options.length > 0 && (
          <section
            aria-label="Dishes suggested by the voice assistant"
            className="mt-5 rounded-2xl border border-swiggy/25 bg-swiggy-light/50 p-4"
          >
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-bold text-ink">🎙 {optionsTitle}</h2>
              <span className="text-xs font-medium text-smoke">Prices include every charge at checkout</span>
            </div>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {options.map((option, index) => (
                <article
                  key={option.item.id}
                  className="flex flex-col gap-2 rounded-xl border border-[#ffd9c7] bg-white p-3.5 shadow-card"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="text-xs font-bold uppercase tracking-wide text-swiggy">Option {index + 1}</p>
                      <h3 className="text-[15px] font-semibold leading-snug text-ink">{option.item.name}</h3>
                      <Link
                        to={`/restaurant/${option.restaurant.id}`}
                        className="text-xs font-medium text-smoke underline-offset-2 hover:text-swiggy hover:underline"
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
                  <p className="line-clamp-2 text-xs text-smoke">{option.item.description}</p>
                  <div className="mt-auto flex items-center justify-between gap-2">
                    <span className="text-base font-bold text-ink">₹{Math.round(option.item.price)}</span>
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

        {/* categories — food photos in circles like Swiggy */}
        <section aria-label="Cuisine categories" className="pt-7">
          <div className="flex items-center justify-between gap-4">
            <h2 className="text-[22px] font-bold tracking-[-0.02em] text-ink sm:text-[24px]">
              {firstName}, what&apos;s on your mind?
            </h2>
            <ScrollArrows label="categories" onScroll={(direction) => scrollRow(categoriesRef, direction)} />
          </div>
          <div
            ref={categoriesRef}
            className="no-scrollbar mt-5 flex gap-5 overflow-x-auto scroll-smooth pb-2 sm:gap-6 lg:gap-7"
          >
            {categories.map((category) => (
              <CategoryThumb
                key={category.name}
                name={category.name}
                active={cuisine === category.name}
                onClick={() => selectCuisine(category.name)}
              />
            ))}
          </div>
          <hr className="mt-6 border-[#eef0f5]" />
        </section>

        {/* top restaurant chains carousel */}
        {showTopChains && (
          <section aria-label="Top restaurant chains" className="pt-7">
            <div className="flex items-center justify-between gap-4">
              <h2 className="text-[22px] font-bold tracking-[-0.02em] text-ink sm:text-[24px]">
                Top restaurant chains in Bengaluru
              </h2>
              <ScrollArrows label="top restaurant chains" onScroll={(direction) => scrollRow(chainsRef, direction)} />
            </div>
            <div
              ref={chainsRef}
              className="no-scrollbar mt-5 flex gap-6 overflow-x-auto scroll-smooth pb-2"
            >
              {topChains.map((restaurant) => (
                <TopChainCard key={restaurant.id} restaurant={restaurant} />
              ))}
            </div>
            <hr className="mt-7 border-[#eef0f5]" />
          </section>
        )}

        {/* restaurant listing */}
        <section aria-label="Restaurants" className="pt-7">
          <h1 className="text-[22px] font-bold tracking-[-0.02em] text-ink sm:text-[24px]">
            Restaurants with online food delivery in Bengaluru
          </h1>

          <div className="mt-4 flex flex-wrap items-center gap-2.5">
            <label
              className={`relative inline-flex min-h-[40px] cursor-pointer items-center gap-1 rounded-xl border px-3.5 text-[14px] shadow-chip transition focus-within:outline focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-swiggy ${
                sort !== "relevance"
                  ? "border-ink bg-ink font-semibold text-white"
                  : "border-[#d3d5df] bg-white font-medium text-ink/90 hover:border-ink/40"
              }`}
            >
              <span className="pointer-events-none inline-flex items-center gap-1">
                {sort === "relevance" ? "Sort By" : SORT_LABELS[sort]}
                <ChevronIcon width={15} height={15} strokeWidth={2.2} aria-hidden />
              </span>
              <select
                value={sort}
                onChange={(event) => setSort(event.target.value as SortKey)}
                aria-label="Sort restaurants"
                className="absolute inset-0 h-full w-full cursor-pointer appearance-none opacity-0"
              >
                {(Object.keys(SORT_LABELS) as SortKey[]).map((key) => (
                  <option key={key} value={key}>
                    {SORT_LABELS[key]}
                  </option>
                ))}
              </select>
            </label>
            {filterChip("Fast Delivery", fastDelivery, () => setFastDelivery((value) => !value))}
            {filterChip("Ratings 4.0+", topRated, () => setTopRated((value) => !value))}
            {filterChip("Pure Veg", pureVeg, () => setPureVeg((value) => !value))}
            {filterChip("Bestseller", bestseller, toggleBestseller)}
            {filterChip("Less than ₹300", costBand === "under300", () =>
              setCostBand((value) => (value === "under300" ? "all" : "under300")),
            )}
            {filterChip("₹300–₹600", costBand === "300to600", () =>
              setCostBand((value) => (value === "300to600" ? "all" : "300to600")),
            )}
            {activeFilterCount > 0 && filterChip("Clear filters", false, clearFilters, "clear-filters", true)}
          </div>

          {/* search / cuisine chips */}
          {(query || cuisine || activeFilterCount > 0) && (
            <div className="mt-3 flex flex-wrap items-center gap-2 text-sm">
              <span className="text-smoke">Showing</span>
              {query && (
                <button
                  type="button"
                  onClick={clearSearch}
                  className="inline-flex min-h-[34px] items-center gap-1.5 rounded-full bg-ink px-3 font-semibold text-white"
                >
                  “{query}” <span aria-hidden>✕</span>
                  <span className="sr-only">Clear search</span>
                </button>
              )}
              {cuisine && (
                <button
                  type="button"
                  onClick={() => selectCuisine(cuisine)}
                  className="inline-flex min-h-[34px] items-center gap-1.5 rounded-full bg-swiggy px-3 font-semibold text-white"
                >
                  {cuisine} <span aria-hidden>✕</span>
                  <span className="sr-only">Clear cuisine filter</span>
                </button>
              )}
              <span className="text-smoke">
                · {visibleRestaurants.length} restaurant{visibleRestaurants.length === 1 ? "" : "s"}
              </span>
            </div>
          )}

          <div className="mt-5">
            {loading && (
              <div
                className="grid gap-x-6 gap-y-8 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4"
                aria-busy="true"
                aria-label="Loading restaurants"
              >
                {[0, 1, 2, 3, 4, 5, 6, 7].map((item) => (
                  <div key={item} className="animate-pulse">
                    <div className="aspect-[16/10] w-full rounded-2xl bg-[#f4f4f5]" />
                    <div className="mt-3 h-4 w-2/3 rounded bg-[#f4f4f5]" />
                    <div className="mt-2 h-3 w-1/2 rounded bg-[#f4f4f5]" />
                    <div className="mt-2 h-3 w-3/4 rounded bg-[#f4f4f5]" />
                  </div>
                ))}
              </div>
            )}

            {!loading && error && (
              <div className="rounded-2xl border border-rose-200 bg-rose-50 p-6 text-center">
                <p className="font-semibold text-rose-700">{error}</p>
                <p className="mt-1 text-sm text-rose-600">Make sure the backend is running on port 8000, then refresh.</p>
              </div>
            )}

            {!loading && !error && visibleRestaurants.length === 0 && (
              <div className="rounded-2xl border border-dashed border-[#d3d5df] bg-white p-10 text-center">
                <span
                  className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-mist text-smoke"
                  aria-hidden
                >
                  <SearchIcon width={24} height={24} />
                </span>
                <p className="mt-3 text-lg font-semibold text-ink">No restaurants matched that search</p>
                <p className="mt-1 text-sm text-smoke">
                  Try a dish like “dosa”, remove a filter, or just ask the mic.
                </p>
                <button
                  type="button"
                  onClick={() => {
                    clearFilters();
                    setParams(new URLSearchParams());
                  }}
                  className="mt-4 min-h-[44px] rounded-xl bg-swiggy px-5 text-sm font-semibold text-white transition hover:bg-swiggy-dark focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
                >
                  Show all restaurants
                </button>
              </div>
            )}

            {!loading && !error && visibleRestaurants.length > 0 && (
              <div
                className="grid gap-x-6 gap-y-8 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4"
                data-highlighted={highlight?.target === "options" ? "true" : "false"}
              >
                {visibleRestaurants.map((restaurant) => (
                  <RestaurantCard key={restaurant.id} restaurant={restaurant} />
                ))}
              </div>
            )}
          </div>

          {query && (
            <p className="mt-8 flex items-center justify-center gap-2 text-sm text-smoke">
              <SearchIcon width={16} height={16} aria-hidden /> Searching restaurants and menus for “{query}”
            </p>
          )}
        </section>
      </div>

      {/* footer */}
      <footer className="mt-14 border-t border-[#eef0f5] bg-[#f8f8f9]">
        <div className="mx-auto grid max-w-[1240px] gap-6 px-4 py-9 sm:grid-cols-[1.4fr_1fr] lg:px-6">
          <div>
            <div className="flex items-center gap-2">
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-swiggy text-white" aria-hidden>
                <MicIcon width={20} height={20} />
              </span>
              <span className="text-xl font-bold tracking-tight text-ink">Zaika</span>
            </div>
            <p className="mt-2 max-w-sm text-sm text-smoke">
              Voice-first food ordering — search, budget, bill and checkout by speaking in English, हिंदी or ಕನ್ನಡ.
            </p>
            <p className="mt-3 text-xs text-smoke/80">
              Demo catalogue with mock restaurants and payments; no real orders are placed outside the app. Food photos:{" "}
              <a
                href="/food/CREDITS.md"
                target="_blank"
                rel="noreferrer"
                className="underline underline-offset-2 hover:text-swiggy"
              >
                CC credits
              </a>
              .
            </p>
          </div>
          <div>
            <p className="text-sm font-semibold text-ink">Popular cuisines</p>
            <div className="mt-2 flex flex-wrap gap-x-4 gap-y-2 text-sm text-smoke">
              {categories.slice(0, 8).map((category) => (
                <button
                  key={category.name}
                  type="button"
                  onClick={() => selectCuisine(category.name)}
                  className="hover:text-swiggy hover:underline"
                >
                  {category.name}
                </button>
              ))}
            </div>
            <p className="mt-4 text-xs text-smoke/80">© 2026 Zaika · Bengaluru</p>
          </div>
        </div>
      </footer>
    </div>
  );
}

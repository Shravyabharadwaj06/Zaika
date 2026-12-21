import { Link } from "react-router-dom";
import type { Restaurant } from "../types";
import { StarIcon } from "./Icons";

const BANNER_STYLES = [
  "from-orange-400 via-amber-300 to-yellow-200",
  "from-rose-400 via-orange-300 to-amber-200",
  "from-emerald-400 via-teal-300 to-lime-200",
  "from-violet-400 via-fuchsia-300 to-orange-200",
  "from-sky-400 via-cyan-300 to-emerald-200",
];

const DISH_EMOJI: [RegExp, string][] = [
  [/dosa|uttapam/i, "🥞"],
  [/idli/i, "🍥"],
  [/biryani/i, "🍛"],
  [/pizza/i, "🍕"],
  [/burger/i, "🍔"],
  [/noodle|wok|manchurian|momo/i, "🍜"],
  [/cake|dessert|brownie|pastry/i, "🍰"],
  [/juice|shake|coffee|tea|lassi|chaas|soda/i, "🥤"],
  [/roll|wrap/i, "🌯"],
];

function bannerEmoji(name: string): string {
  for (const [pattern, emoji] of DISH_EMOJI) {
    if (pattern.test(name)) return emoji;
  }
  return "🍽️";
}

function bannerStyle(id: string): string {
  let hash = 0;
  for (const char of id) hash = (hash * 31 + char.charCodeAt(0)) % 997;
  return BANNER_STYLES[hash % BANNER_STYLES.length];
}

export function RestaurantCard({ restaurant }: { restaurant: Restaurant }) {
  return (
    <Link
      to={`/restaurant/${restaurant.id}`}
      className="group flex flex-col overflow-hidden rounded-3xl border border-orange-100 bg-white shadow-card transition hover:-translate-y-0.5 hover:shadow-lg focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
    >
      <div className={`relative flex h-36 items-center justify-center bg-gradient-to-br ${bannerStyle(restaurant.id)}`}>
        <span className="text-6xl drop-shadow-sm transition group-hover:scale-110" aria-hidden>
          {bannerEmoji(restaurant.name)}
        </span>
        {restaurant.veg_only && (
          <span className="absolute left-3 top-3 rounded-full bg-white/90 px-2.5 py-1 text-[11px] font-bold text-veg">
            ● Pure Veg
          </span>
        )}
        {restaurant.tags.includes("bestseller") && (
          <span className="absolute bottom-3 left-3 rounded-full bg-slate-900/80 px-2.5 py-1 text-[11px] font-semibold text-white">
            ★ Bestseller
          </span>
        )}
      </div>
      <div className="flex flex-1 flex-col gap-1 p-4">
        <div className="flex items-start justify-between gap-2">
          <h3 className="text-base font-bold leading-snug text-slate-900">{restaurant.name}</h3>
          <span className="flex shrink-0 items-center gap-1 rounded-lg bg-emerald-600 px-1.5 py-0.5 text-xs font-bold text-white">
            <StarIcon width={11} height={11} />
            {restaurant.rating.toFixed(1)}
          </span>
        </div>
        <p className="text-sm text-slate-500">{restaurant.cuisines.slice(0, 3).join(" · ")}</p>
        <p className="text-xs text-slate-400">
          {restaurant.area} · {restaurant.rating_count.toLocaleString("en-IN")} ratings
        </p>
        <div className="mt-2 flex items-center justify-between border-t border-dashed border-slate-200 pt-2 text-xs font-semibold text-slate-600">
          <span className="inline-flex items-center gap-1">⏱ {restaurant.delivery_time_min} min</span>
          <span>₹{restaurant.cost_for_two} for two</span>
        </div>
      </div>
    </Link>
  );
}

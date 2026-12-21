import { Link } from "react-router-dom";
import type { Restaurant } from "../types";
import { StarIcon, TagIcon } from "./Icons";

const BANNER_STYLES = [
  "from-orange-400 via-amber-300 to-yellow-100",
  "from-rose-400 via-orange-300 to-amber-100",
  "from-emerald-400 via-teal-300 to-lime-100",
  "from-violet-400 via-fuchsia-300 to-orange-100",
  "from-sky-400 via-cyan-300 to-emerald-100",
  "from-red-400 via-rose-300 to-orange-100",
];

const DISH_EMOJI: [RegExp, string][] = [
  [/dosa|uttapam/i, "🥞"],
  [/idli/i, "🍥"],
  [/biryani/i, "🍛"],
  [/pizza/i, "🍕"],
  [/burger/i, "🍔"],
  [/noodle|wok|manchurian|momo/i, "🍜"],
  [/cake|dessert|brownie|pastry/i, "🍰"],
  [/juice|shake|coffee|tea|lassi|chaas|soda|cool bar/i, "🥤"],
  [/roll|wrap/i, "🌯"],
  [/chaat/i, "🥗"],
  [/thali|mess|tiffin/i, "🍱"],
  [/fish|coastal|seafood|curry/i, "🍤"],
  [/punjabi|tadka/i, "🍲"],
];

// Matches the "offers" line on Swiggy cards, using the restaurant's real tags.
const PROMO_TEXT: Record<string, string> = {
  bestseller: "Bestseller in your area",
  budget: "Pocket-friendly meals",
  family: "Great for family meals",
  celebration: "Perfect for celebrations",
  evening: "Evening snack deals",
  "late-night": "Late-night cravings sorted",
  meals: "Wholesome meals",
  seafood: "Fresh catch of the day",
  spicy: "Fiery & flavourful",
  tiffin: "Homely tiffin specials",
  unlimited: "Unlimited thali",
};

const TAG_ORDER = [
  "bestseller",
  "budget",
  "family",
  "celebration",
  "evening",
  "late-night",
  "meals",
  "seafood",
  "spicy",
  "tiffin",
  "unlimited",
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

function promoText(tags: string[]): string {
  const tag = TAG_ORDER.find((candidate) => tags.includes(candidate));
  return tag ? PROMO_TEXT[tag] : "Free delivery available";
}

export function RestaurantCard({ restaurant }: { restaurant: Restaurant }) {
  const distanceKm = (restaurant.delivery_time_min * 0.22).toFixed(1);
  return (
    <Link
      to={`/restaurant/${restaurant.id}`}
      className="group flex flex-col focus-visible:outline-none"
    >
      {/* thumbnail */}
      <div
        className={`relative flex h-[168px] items-center justify-center overflow-hidden rounded-2xl bg-gradient-to-br ${bannerStyle(restaurant.id)}`}
      >
        <span className="text-7xl drop-shadow-sm transition duration-300 group-hover:scale-110" aria-hidden>
          {bannerEmoji(restaurant.name)}
        </span>
        {/* veg / non-veg mark */}
        <span
          className={`absolute left-3 top-3 inline-flex h-6 w-6 items-center justify-center rounded-md border-2 bg-white ${
            restaurant.veg_only ? "border-veg text-veg" : "border-nonveg text-nonveg"
          }`}
          title={restaurant.veg_only ? "Pure vegetarian" : "Serves non-vegetarian"}
          aria-label={restaurant.veg_only ? "Pure vegetarian" : "Serves non-vegetarian"}
          role="img"
        >
          <span className="h-2.5 w-2.5 rounded-full bg-current" />
        </span>
        {restaurant.tags.includes("bestseller") && (
          <span className="absolute bottom-3 left-3 rounded-lg bg-white/95 px-2.5 py-1 text-[11px] font-extrabold uppercase tracking-wide text-slate-800 shadow-sm">
            ★ Bestseller
          </span>
        )}
      </div>

      {/* details */}
      <div className="mt-3 flex items-start justify-between gap-2">
        <h3 className="truncate text-[17px] font-bold leading-snug text-slate-900 group-hover:text-swiggy">
          {restaurant.name}
        </h3>
        <span className="mt-0.5 flex shrink-0 items-center gap-1 rounded-md bg-emerald-600 px-1.5 py-0.5 text-xs font-bold text-white">
          <StarIcon width={11} height={11} />
          {restaurant.rating.toFixed(1)}
        </span>
      </div>
      <p className="mt-0.5 truncate text-sm text-slate-500">{restaurant.cuisines.slice(0, 3).join(", ")}</p>
      <p className="mt-0.5 flex items-center justify-between gap-2 text-sm text-slate-500">
        <span className="truncate">
          {restaurant.area} · {distanceKm} km
        </span>
        <span className="shrink-0 font-medium text-slate-600">
          {restaurant.delivery_time_min}–{restaurant.delivery_time_min + 5} mins
        </span>
      </p>
      <p className="mt-2 flex items-center gap-1.5 border-t border-dashed border-slate-200 pt-2 text-[13px] font-semibold text-slate-700">
        <TagIcon width={15} height={15} className="shrink-0 text-emerald-600" />
        <span className="truncate">{promoText(restaurant.tags)}</span>
        <span className="ml-auto shrink-0 text-xs font-medium text-slate-500">₹{restaurant.cost_for_two} for two</span>
      </p>
    </Link>
  );
}

import { useState } from "react";
import { Link } from "react-router-dom";
import type { Restaurant } from "../types";
import { MicIcon, StarIcon } from "./Icons";

/** Local Swiggy-style food photo for a restaurant (see public/food/CREDITS.md). */
export function restaurantImage(restaurant: Pick<Restaurant, "id" | "image">): string {
  return `/food/r-${restaurant.image || restaurant.id}.jpg`;
}

function Photo({ restaurant, className = "" }: { restaurant: Restaurant; className?: string }) {
  const [failed, setFailed] = useState(false);
  if (failed) {
    return (
      <div
        className={`flex h-full w-full items-center justify-center bg-gradient-to-br from-[#fff1eb] via-[#ffe1d2] to-[#ffd0b8] text-swiggy ${className}`}
        aria-hidden
      >
        <MicIcon width={34} height={34} />
      </div>
    );
  }
  return (
    <img
      src={restaurantImage(restaurant)}
      alt=""
      loading="lazy"
      decoding="async"
      onError={() => setFailed(true)}
      className={`h-full w-full object-cover transition duration-500 ease-out group-hover:scale-[1.04] ${className}`}
    />
  );
}

function RatingRow({ restaurant }: { restaurant: Restaurant }) {
  return (
    <p className="mt-1 flex items-center gap-1.5 text-[14px] leading-5">
      <span className="flex h-[18px] w-[18px] shrink-0 items-center justify-center rounded-full bg-rating text-white">
        <StarIcon width={10} height={10} aria-hidden />
      </span>
      <span className="font-semibold text-rating">{restaurant.rating.toFixed(1)}</span>
      <span aria-hidden className="text-smoke">
        •
      </span>
      <span className="font-medium text-ink/80">
        {restaurant.delivery_time_min}–{restaurant.delivery_time_min + 5} mins
      </span>
    </p>
  );
}

/** Main listing card — Swiggy's 4-column restaurant card (photo, name, green rating • time, cuisines, area). */
export function RestaurantCard({ restaurant }: { restaurant: Restaurant }) {
  return (
    <Link
      to={`/restaurant/${restaurant.id}`}
      className="group flex flex-col rounded-2xl focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-swiggy"
    >
      <div className="relative aspect-[16/10] w-full overflow-hidden rounded-2xl bg-mist shadow-card">
        <Photo restaurant={restaurant} />
        {restaurant.tags.includes("bestseller") && (
          <span className="absolute left-3 top-3 rounded-lg bg-white/95 px-2 py-0.5 text-[11px] font-bold uppercase tracking-wide text-ink shadow-sm">
            Bestseller
          </span>
        )}
      </div>

      <h3 className="mt-3 truncate text-[17px] font-semibold leading-snug text-ink transition group-hover:text-swiggy">
        {restaurant.name}
      </h3>
      <RatingRow restaurant={restaurant} />
      <p className="mt-1 truncate text-[14px] leading-5 text-smoke">
        {restaurant.cuisines.slice(0, 3).join(", ")}
      </p>
      <p className="mt-0.5 truncate text-[14px] leading-5 text-smoke">{restaurant.area}</p>
    </Link>
  );
}

/** "Top restaurant chains" carousel card with Swiggy's coral free-delivery ribbon. */
export function TopChainCard({ restaurant }: { restaurant: Restaurant }) {
  const showRibbon = restaurant.tags.includes("budget");
  return (
    <Link
      to={`/restaurant/${restaurant.id}`}
      className="group flex w-[270px] shrink-0 flex-col rounded-2xl focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-swiggy sm:w-[292px]"
    >
      <div className="relative aspect-[16/10] w-full overflow-hidden rounded-2xl bg-mist shadow-card">
        <Photo restaurant={restaurant} />
        {showRibbon && (
          <span className="absolute left-0 top-3 inline-flex items-center rounded-r-lg bg-gradient-to-r from-[#ff5f7e] to-[#ff7a59] px-3 py-1 text-[12px] font-bold text-white shadow-[0_2px_8px_rgba(255,95,126,0.35)]">
            Free delivery
          </span>
        )}
      </div>
      <h3 className="mt-3 truncate text-[18px] font-semibold leading-snug text-ink transition group-hover:text-swiggy">
        {restaurant.name}
      </h3>
      <RatingRow restaurant={restaurant} />
      <p className="mt-1 truncate text-[14px] leading-5 text-smoke">
        {restaurant.cuisines.slice(0, 3).join(", ")}
      </p>
    </Link>
  );
}

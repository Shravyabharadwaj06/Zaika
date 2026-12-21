import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useApp } from "../state/AppContext";
import { CartIcon, ChevronIcon, CloseIcon, MicIcon, SearchIcon } from "./Icons";
import { LocationModal } from "./LocationModal";

export function Header() {
  const { cart, user, location } = useApp();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [query, setQuery] = useState(params.get("q") ?? "");
  const [locationOpen, setLocationOpen] = useState(false);
  const searchRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    setQuery(params.get("q") ?? "");
  }, [params]);

  const area = location.area || location.city || "Set location";
  const locationLabel = location.label || area;
  const firstName = user?.name?.trim().split(/\s+/)[0] ?? "";
  const count = cart?.item_count ?? 0;
  const total = Math.round(cart?.bill.total ?? 0);

  const onSearch = (event: React.FormEvent) => {
    event.preventDefault();
    const trimmed = query.trim();
    navigate(trimmed ? `/?q=${encodeURIComponent(trimmed)}` : "/");
  };

  return (
    <>
      <header className="sticky top-0 z-40 bg-white shadow-header">
        <div className="mx-auto flex max-w-[1240px] flex-wrap items-center gap-x-4 gap-y-3 px-4 py-3 sm:py-3.5 lg:gap-x-5 lg:px-6">
          {/* brand mark */}
          <Link
            to="/"
            className="flex shrink-0 items-center rounded-2xl focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-4 focus-visible:outline-swiggy"
            aria-label="Zaika home"
          >
            <span
              className="flex h-11 w-11 items-center justify-center rounded-2xl bg-swiggy text-white shadow-[0_4px_14px_rgba(255,82,0,0.3)]"
              aria-hidden
            >
              <MicIcon width={24} height={24} />
            </span>
          </Link>

          {/* location — styled like Swiggy's underlined location dropdown */}
          <button
            type="button"
            onClick={() => setLocationOpen(true)}
            className="flex min-w-0 items-center rounded-lg py-1 text-left focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-swiggy"
            aria-label={`Deliver to ${locationLabel}. Change location`}
            aria-haspopup="dialog"
          >
            <span className="flex min-w-0 flex-col items-start">
              <span className="text-[11px] font-semibold leading-none text-smoke">Deliver to</span>
              <span className="mt-0.5 flex min-w-0 items-center gap-1 text-[15px] font-semibold leading-none text-ink">
                <span className="max-w-[92px] truncate underline decoration-ink decoration-2 underline-offset-[6px] sm:max-w-[160px]">
                  {area}
                </span>
                <ChevronIcon width={15} height={15} strokeWidth={2.8} className="shrink-0 text-swiggy" aria-hidden />
              </span>
            </span>
          </button>

          {/* search */}
          <form
            onSubmit={onSearch}
            className="order-last w-full sm:order-none sm:ml-auto sm:w-auto sm:max-w-[420px] sm:flex-1"
            role="search"
          >
            <div className="flex h-11 items-center gap-2 rounded-xl border border-[#d3d5df] bg-white pl-3 transition focus-within:border-swiggy focus-within:ring-2 focus-within:ring-swiggy/15">
              <SearchIcon width={18} height={18} className="shrink-0 text-smoke" aria-hidden />
              <label htmlFor="header-search" className="sr-only">
                Search restaurants or dishes
              </label>
              <input
                ref={searchRef}
                id="header-search"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Search for restaurant and food"
                className="h-full min-w-0 flex-1 bg-transparent text-[14px] font-medium text-ink outline-none placeholder:font-normal placeholder:text-smoke"
                autoComplete="off"
                enterKeyHint="search"
              />
              {query && (
                <button
                  type="button"
                  onClick={() => {
                    setQuery("");
                    searchRef.current?.focus();
                  }}
                  aria-label="Clear search"
                  className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-smoke transition hover:bg-mist hover:text-ink focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy"
                >
                  <CloseIcon width={15} height={15} />
                </button>
              )}
              <button
                type="submit"
                className="mr-1 min-h-[34px] shrink-0 rounded-lg bg-swiggy px-3.5 text-sm font-semibold text-white transition hover:bg-swiggy-dark focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
              >
                Search
              </button>
            </div>
          </form>

          {/* offers + account + cart */}
          <div className="ml-auto flex shrink-0 items-center gap-2 sm:gap-3 lg:gap-4">
            <Link
              to="/offers"
              className="relative inline-flex items-center rounded-lg px-1 py-2 text-[14px] font-semibold text-ink/90 transition hover:text-swiggy focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy sm:text-[15px]"
            >
              Offers
              <span className="ml-1 hidden align-super text-[9px] font-extrabold uppercase tracking-wide text-swiggy sm:inline">
                NEW
              </span>
            </Link>
            {user && (
              <Link
                to="/profile"
                className="flex items-center gap-2 rounded-full p-0.5 pr-1 text-[15px] font-semibold text-ink transition hover:text-swiggy focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
                aria-label={`Profile for ${user.name}`}
              >
                <span
                  className="flex h-9 w-9 items-center justify-center rounded-full bg-swiggy-light text-sm font-bold text-swiggy-dark"
                  aria-hidden
                >
                  {user.name.charAt(0).toUpperCase()}
                </span>
                <span className="hidden max-w-[120px] truncate md:inline">Hi, {firstName}</span>
              </Link>
            )}
            <Link
              to="/cart"
              className="relative flex h-11 items-center gap-2 rounded-xl border border-[#d3d5df] bg-white px-3 text-[15px] font-semibold text-ink transition hover:border-swiggy hover:text-swiggy focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy sm:px-3.5"
              aria-label={`Cart, ${count} items, total ${total} rupees`}
            >
              <CartIcon width={20} height={20} className="text-swiggy" aria-hidden />
              <span className="tabular-nums">{count > 0 ? `₹${total}` : "Cart"}</span>
              {count > 0 && (
                <span className="absolute -right-2 -top-2 flex h-5 min-w-5 items-center justify-center rounded-full bg-swiggy px-1.5 text-[11px] font-bold text-white ring-2 ring-white">
                  {count}
                </span>
              )}
            </Link>
          </div>
        </div>
      </header>
      <LocationModal open={locationOpen} onClose={() => setLocationOpen(false)} />
    </>
  );
}

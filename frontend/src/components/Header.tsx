import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useApp } from "../state/AppContext";
import { CartIcon, ChevronIcon, MicIcon, PinIcon, SearchIcon } from "./Icons";

export function Header() {
  const { cart, addresses, user } = useApp();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [query, setQuery] = useState(params.get("q") ?? "");

  useEffect(() => {
    setQuery(params.get("q") ?? "");
  }, [params]);

  const defaultAddress = addresses.find((address) => address.is_default) ?? addresses[0];
  const locationLabel = defaultAddress
    ? `${defaultAddress.area}, ${defaultAddress.city}`
    : "Set your location";
  const count = cart?.item_count ?? 0;
  const total = Math.round(cart?.bill.total ?? 0);

  const onSearch = (event: React.FormEvent) => {
    event.preventDefault();
    const trimmed = query.trim();
    navigate(trimmed ? `/?q=${encodeURIComponent(trimmed)}` : "/");
  };

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200 bg-white shadow-[0_2px_10px_rgba(15,23,42,0.06)]">
      <div className="mx-auto flex max-w-[1200px] flex-wrap items-center gap-x-5 gap-y-2 px-4 py-3">
        {/* brand */}
        <Link
          to="/"
          className="flex shrink-0 items-center gap-2 rounded-xl focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
          aria-label="Zaika home"
        >
          <span
            className="flex h-10 w-10 items-center justify-center rounded-2xl bg-swiggy text-white shadow-[0_4px_12px_rgba(252,128,25,0.35)]"
            aria-hidden
          >
            <MicIcon width={22} height={22} />
          </span>
          <span className="text-2xl font-extrabold leading-none tracking-tight text-swiggy">Zaika</span>
        </Link>

        {/* deliver-to */}
        <div className="hidden min-w-0 items-center gap-1.5 sm:flex">
          <PinIcon width={20} height={20} className="shrink-0 text-swiggy" />
          <div className="min-w-0 leading-tight">
            <span className="flex items-center gap-0.5 text-[11px] font-bold uppercase tracking-wide text-slate-500">
              Deliver to <ChevronIcon width={12} height={12} strokeWidth={2.4} />
            </span>
            <span className="block max-w-[190px] truncate text-sm font-bold text-slate-800">{locationLabel}</span>
          </div>
        </div>

        {/* search */}
        <form onSubmit={onSearch} className="order-last w-full sm:order-none sm:flex-1" role="search">
          <div className="flex items-center gap-2 rounded-xl border border-slate-300 bg-slate-50 px-3 transition focus-within:border-swiggy focus-within:bg-white focus-within:ring-2 focus-within:ring-swiggy/20">
            <SearchIcon width={18} height={18} className="shrink-0 text-slate-500" />
            <label htmlFor="header-search" className="sr-only">
              Search restaurants or dishes
            </label>
            <input
              id="header-search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search for restaurant and food"
              className="min-h-[46px] w-full bg-transparent text-[15px] text-slate-800 outline-none placeholder:text-slate-400"
              autoComplete="off"
              enterKeyHint="search"
            />
            <button
              type="submit"
              className="min-h-[36px] shrink-0 border-l border-slate-300 pl-3 text-sm font-bold text-swiggy transition hover:text-swiggy-dark focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
            >
              Search
            </button>
          </div>
        </form>

        {/* account + cart */}
        <div className="ml-auto flex shrink-0 items-center gap-2">
          {user && (
            <span className="hidden items-center gap-2 rounded-xl px-2 py-1.5 text-sm font-semibold text-slate-700 xl:flex">
              <span
                className="flex h-8 w-8 items-center justify-center rounded-full bg-swiggy-light text-sm font-extrabold text-swiggy-dark"
                aria-hidden
              >
                {user.name.charAt(0)}
              </span>
              Hi, {user.name.split(" ")[0]}
            </span>
          )}
          <Link
            to="/cart"
            className="relative flex min-h-[48px] items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-bold text-swiggy-dark transition hover:border-swiggy hover:bg-swiggy-light focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
            aria-label={`Cart, ${count} items, total ${total} rupees`}
          >
            <CartIcon width={20} height={20} className="text-swiggy" />
            <span>{count > 0 ? `₹${total}` : "Cart"}</span>
            {count > 0 && (
              <span className="absolute -right-1.5 -top-1.5 flex h-6 min-w-6 items-center justify-center rounded-full bg-emerald-600 px-1.5 text-xs font-bold text-white">
                {count}
              </span>
            )}
          </Link>
        </div>
      </div>
    </header>
  );
}

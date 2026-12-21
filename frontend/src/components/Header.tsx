import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useApp } from "../state/AppContext";
import { CartIcon, MicIcon, PinIcon, SearchIcon } from "./Icons";

export function Header() {
  const { cart, addresses } = useApp();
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
    <header className="sticky top-0 z-40 border-b border-orange-100 bg-white/95 shadow-sm backdrop-blur">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-3 px-4 py-3">
        <Link
          to="/"
          className="flex items-center gap-2 rounded-xl focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
          aria-label="Zaika home"
        >
          <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-swiggy text-white shadow" aria-hidden>
            <MicIcon width={22} height={22} />
          </span>
          <span className="leading-tight">
            <span className="block text-xl font-extrabold tracking-tight text-swiggy">Zaika</span>
            <span className="hidden text-[11px] font-medium text-slate-500 sm:block">Don&apos;t navigate. Just speak.</span>
          </span>
        </Link>

        <div className="ml-1 flex min-w-0 items-center gap-1.5 rounded-full bg-slate-100 px-3 py-2 text-sm">
          <PinIcon width={16} height={16} className="shrink-0 text-swiggy" />
          <span className="truncate font-semibold text-slate-700">{locationLabel}</span>
        </div>

        <div className="ml-auto flex items-center gap-2">
          <Link
            to="/cart"
            className="relative flex min-h-[48px] items-center gap-2 rounded-full border border-orange-200 bg-swiggy-light px-4 text-sm font-bold text-swiggy-dark transition hover:bg-orange-100 focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
            aria-label={`Cart, ${count} items, total ${total} rupees`}
          >
            <CartIcon width={20} height={20} />
            <span className="hidden sm:inline">{count > 0 ? `₹${total}` : "Cart"}</span>
            {count > 0 && (
              <span className="absolute -right-1.5 -top-1.5 flex h-6 min-w-6 items-center justify-center rounded-full bg-emerald-600 px-1.5 text-xs font-bold text-white">
                {count}
              </span>
            )}
          </Link>
        </div>

        <form onSubmit={onSearch} className="order-last w-full sm:order-none sm:flex-1 sm:basis-64" role="search">
          <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-slate-50 px-3 focus-within:border-swiggy focus-within:bg-white focus-within:ring-2 focus-within:ring-swiggy/25">
            <SearchIcon width={18} height={18} className="shrink-0 text-slate-400" />
            <label htmlFor="header-search" className="sr-only">
              Search restaurants or dishes
            </label>
            <input
              id="header-search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search restaurants or dishes — try 'dosa'"
              className="min-h-[46px] w-full bg-transparent text-[15px] text-slate-800 outline-none placeholder:text-slate-400"
              autoComplete="off"
              enterKeyHint="search"
            />
            <button
              type="submit"
              className="min-h-[36px] shrink-0 rounded-xl bg-swiggy px-3 text-sm font-bold text-white transition hover:bg-swiggy-dark focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
            >
              Search
            </button>
          </div>
        </form>
      </div>
    </header>
  );
}

import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import { useApp } from "../state/AppContext";
import type { LocationCity } from "../types";
import { CheckIcon, CloseIcon, PinIcon, SearchIcon } from "./Icons";

interface Props {
  open: boolean;
  onClose: () => void;
}

export function LocationModal({ open, onClose }: Props) {
  const { addresses, location, updateLocation } = useApp();
  const [cities, setCities] = useState<LocationCity[]>([]);
  const [cityName, setCityName] = useState(location.city);
  const [filter, setFilter] = useState("");
  const [loading, setLoading] = useState(false);
  const [busyKey, setBusyKey] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setCityName(location.city);
    setFilter("");
    setError(null);
    let cancelled = false;
    setLoading(true);
    api
      .locations()
      .then((result) => {
        if (!cancelled) setCities(result.cities);
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Could not load serviceable locations.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [open, location.city]);

  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  const activeCity = useMemo(
    () => cities.find((city) => city.name === cityName) ?? cities[0] ?? null,
    [cities, cityName],
  );

  const visibleAreas = useMemo(() => {
    if (!activeCity) return [];
    const needle = filter.trim().toLowerCase();
    if (!needle) return activeCity.areas;
    return activeCity.areas.filter(
      (area) => area.name.toLowerCase().includes(needle) || area.pincode.includes(needle),
    );
  }, [activeCity, filter]);

  if (!open) return null;

  const chooseAddress = async (addressId: string) => {
    setBusyKey(`address-${addressId}`);
    setError(null);
    try {
      await updateLocation({ addressId });
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not switch location.");
    } finally {
      setBusyKey(null);
    }
  };

  const chooseArea = async (name: string) => {
    if (!activeCity) return;
    setBusyKey(`area-${activeCity.name}-${name}`);
    setError(null);
    try {
      await updateLocation({ city: activeCity.name, area: name });
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not switch location.");
    } finally {
      setBusyKey(null);
    }
  };

  return (
    <div
      className="fixed inset-0 z-[60] flex items-end justify-center bg-ink/50 p-0 backdrop-blur-[2px] sm:items-center sm:p-4"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="location-dialog-title"
        className="flex max-h-[92dvh] w-full max-w-2xl flex-col overflow-hidden rounded-t-3xl bg-white shadow-panel sm:rounded-3xl"
      >
        <div className="flex items-start justify-between gap-3 border-b border-slate-100 px-5 py-4 sm:px-6">
          <div>
            <h2 id="location-dialog-title" className="text-xl font-extrabold tracking-tight text-ink">
              Choose delivery location
            </h2>
            <p className="mt-1 text-sm text-smoke">
              Saved addresses or explore another city — restaurants update instantly.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close location picker"
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full text-smoke transition hover:bg-mist hover:text-ink focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy"
          >
            <CloseIcon width={20} height={20} />
          </button>
        </div>

        <div className="overflow-y-auto px-5 py-4 sm:px-6">
          <section aria-label="Saved addresses">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-xs font-bold uppercase tracking-widest text-smoke">Saved addresses</h3>
              <Link
                to="/profile"
                onClick={onClose}
                className="text-xs font-bold text-swiggy underline-offset-2 hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy"
              >
                Manage addresses
              </Link>
            </div>
            <div className="mt-2.5 grid gap-2 sm:grid-cols-2">
              {addresses.map((address) => {
                const selected = location.address_id === address.id;
                const busy = busyKey === `address-${address.id}`;
                return (
                  <button
                    key={address.id}
                    type="button"
                    disabled={Boolean(busyKey)}
                    onClick={() => void chooseAddress(address.id)}
                    className={`flex items-start gap-3 rounded-2xl border p-3.5 text-left transition disabled:opacity-60 focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy ${
                      selected
                        ? "border-swiggy bg-swiggy-light/70 ring-2 ring-swiggy/20"
                        : "border-slate-200 hover:border-orange-300 hover:bg-orange-50/40"
                    }`}
                  >
                    <span
                      className={`mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${
                        selected ? "bg-swiggy text-white" : "bg-orange-50 text-swiggy"
                      }`}
                      aria-hidden
                    >
                      {selected ? <CheckIcon width={18} height={18} /> : <PinIcon width={18} height={18} />}
                    </span>
                    <span className="min-w-0">
                      <span className="block text-sm font-extrabold text-ink">
                        {address.label}
                        {address.is_default && (
                          <span className="ml-2 rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-emerald-700">
                            Default
                          </span>
                        )}
                      </span>
                      <span className="mt-0.5 block truncate text-xs font-medium text-smoke">
                        {address.line1}
                      </span>
                      <span className="block truncate text-xs text-smoke">
                        {address.area}, {address.city}
                      </span>
                      {busy && <span className="mt-1 block text-[11px] font-bold text-swiggy">Switching…</span>}
                    </span>
                  </button>
                );
              })}
            </div>
          </section>

          <section aria-label="Explore other locations" className="mt-6">
            <h3 className="text-xs font-bold uppercase tracking-widest text-smoke">Explore cities</h3>
            <div className="no-scrollbar mt-2.5 flex gap-2 overflow-x-auto pb-1">
              {cities.map((city) => (
                <button
                  key={city.name}
                  type="button"
                  onClick={() => {
                    setCityName(city.name);
                    setFilter("");
                  }}
                  aria-pressed={activeCity?.name === city.name}
                  className={`min-h-[40px] shrink-0 rounded-xl border px-3.5 text-sm font-semibold transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy ${
                    activeCity?.name === city.name
                      ? "border-ink bg-ink text-white"
                      : "border-[#d3d5df] bg-white text-ink hover:border-swiggy"
                  }`}
                >
                  {city.name}
                  <span
                    className={`ml-1.5 text-xs font-medium ${
                      activeCity?.name === city.name ? "text-white/75" : "text-smoke"
                    }`}
                  >
                    {city.restaurant_count}
                  </span>
                </button>
              ))}
            </div>

            {activeCity && (
              <>
                <div className="mt-3 flex items-center gap-2 rounded-xl border border-[#d3d5df] px-3 focus-within:border-swiggy focus-within:ring-2 focus-within:ring-swiggy/15">
                  <SearchIcon width={17} height={17} className="shrink-0 text-smoke" aria-hidden />
                  <label htmlFor="location-area-search" className="sr-only">
                    Search area in {activeCity.name}
                  </label>
                  <input
                    id="location-area-search"
                    value={filter}
                    onChange={(event) => setFilter(event.target.value)}
                    placeholder={`Search area or pincode in ${activeCity.name}`}
                    className="h-11 min-w-0 flex-1 bg-transparent text-sm text-ink outline-none placeholder:text-smoke"
                    autoComplete="off"
                  />
                </div>
                <p className="mt-2 text-xs text-smoke">
                  {activeCity.restaurant_count} restaurant{activeCity.restaurant_count === 1 ? "" : "s"} deliver from{" "}
                  {activeCity.name}. Pick where you are browsing.
                </p>
                <div className="mt-2.5 grid gap-2 sm:grid-cols-2">
                  {visibleAreas.map((area) => {
                    const busy = busyKey === `area-${activeCity.name}-${area.name}`;
                    const selected =
                      location.city === activeCity.name &&
                      location.area === area.name &&
                      !location.address_id;
                    return (
                      <button
                        key={area.name}
                        type="button"
                        disabled={Boolean(busyKey)}
                        onClick={() => void chooseArea(area.name)}
                        className={`flex min-h-[48px] items-center justify-between gap-2 rounded-xl border px-3.5 text-left text-sm transition disabled:opacity-60 focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy ${
                          selected
                            ? "border-swiggy bg-swiggy-light font-bold text-swiggy-dark"
                            : "border-slate-200 text-ink hover:border-swiggy hover:bg-orange-50/50"
                        }`}
                      >
                        <span className="font-semibold">{busy ? "Switching…" : area.name}</span>
                        <span className="shrink-0 text-xs text-smoke">{area.pincode}</span>
                      </button>
                    );
                  })}
                  {visibleAreas.length === 0 && (
                    <p className="col-span-full rounded-xl bg-slate-50 px-3 py-4 text-center text-sm text-smoke">
                      No serviceable area matches that search in {activeCity.name}.
                    </p>
                  )}
                </div>
                <p className="mt-3 rounded-xl bg-orange-50 px-3.5 py-2.5 text-xs leading-relaxed text-orange-900">
                  Exploring a city changes the restaurants shown. To order there, add a saved address in that city
                  from your profile or at checkout.
                </p>
              </>
            )}

            {loading && <p className="mt-3 text-sm text-smoke">Loading serviceable locations…</p>}
            {error && (
              <p role="alert" className="mt-3 rounded-xl bg-rose-50 px-3 py-2.5 text-sm font-semibold text-rose-700">
                {error}
              </p>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}

import { useEffect, useMemo, useState } from "react";
import { api } from "../lib/api";
import type { Address, LocationCity } from "../types";

interface Props {
  initial?: Address | null;
  defaultCity?: string;
  submitLabel?: string;
  onSubmit: (payload: Omit<Address, "id">) => Promise<void>;
  onCancel?: () => void;
}

const inputClass =
  "h-11 w-full rounded-xl border border-[#d3d5df] bg-white px-3.5 text-sm font-medium text-ink outline-none transition placeholder:font-normal placeholder:text-smoke focus:border-swiggy focus:ring-2 focus:ring-swiggy/15";

export function AddressForm({ initial, defaultCity = "Bengaluru", submitLabel = "Save address", onSubmit, onCancel }: Props) {
  const [cities, setCities] = useState<LocationCity[]>([]);
  const [label, setLabel] = useState(initial?.label ?? "Home");
  const [line1, setLine1] = useState(initial?.line1 ?? "");
  const [line2, setLine2] = useState(initial?.line2 ?? "");
  const [area, setArea] = useState(initial?.area ?? "");
  const [city, setCity] = useState(initial?.city ?? defaultCity);
  const [pincode, setPincode] = useState(initial?.pincode ?? "");
  const [isDefault, setIsDefault] = useState(initial?.is_default ?? false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    api
      .locations()
      .then((result) => {
        if (!cancelled) setCities(result.cities);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, []);

  const activeCity = useMemo(() => cities.find((item) => item.name === city), [cities, city]);
  const datalistId = `area-options-${initial?.id ?? "new"}`;

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    if (line1.trim().length < 3) {
      setError("Enter your flat, house or building number.");
      return;
    }
    if (!area.trim()) {
      setError("Enter or choose a locality.");
      return;
    }
    if (!city.trim()) {
      setError("Choose a delivery city.");
      return;
    }
    if (!/^[0-9]{6}$/.test(pincode.trim())) {
      setError("Enter a valid 6-digit pincode.");
      return;
    }
    setSubmitting(true);
    try {
      await onSubmit({
        label: label.trim() || "Home",
        line1: line1.trim(),
        line2: line2.trim(),
        area: area.trim(),
        city,
        pincode: pincode.trim(),
        is_default: isDefault,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save this address.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-3.5" noValidate>
      <div className="grid gap-3.5 sm:grid-cols-2">
        <div>
          <label htmlFor={`${datalistId}-label`} className="mb-1 block text-xs font-bold uppercase tracking-wide text-slate-500">
            Address label
          </label>
          <input
            id={`${datalistId}-label`}
            value={label}
            onChange={(event) => setLabel(event.target.value)}
            placeholder="Home, Work, Hostel"
            maxLength={30}
            className={inputClass}
          />
        </div>
        <div>
          <label htmlFor={`${datalistId}-city`} className="mb-1 block text-xs font-bold uppercase tracking-wide text-slate-500">
            City
          </label>
          <select
            id={`${datalistId}-city`}
            value={city}
            onChange={(event) => {
              setCity(event.target.value);
              setArea("");
              setPincode("");
            }}
            className={inputClass}
          >
            {(cities.length > 0 ? cities.map((item) => item.name) : [city]).map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div>
        <label htmlFor={`${datalistId}-line1`} className="mb-1 block text-xs font-bold uppercase tracking-wide text-slate-500">
          Flat, house or building
        </label>
        <input
          id={`${datalistId}-line1`}
          value={line1}
          onChange={(event) => setLine1(event.target.value)}
          placeholder="Flat 302, Sri Krishna Residency"
          maxLength={140}
          className={inputClass}
          autoComplete="address-line1"
        />
      </div>

      <div>
        <label htmlFor={`${datalistId}-line2`} className="mb-1 block text-xs font-bold uppercase tracking-wide text-slate-500">
          Street or landmark <span className="font-medium normal-case tracking-normal text-slate-400">(optional)</span>
        </label>
        <input
          id={`${datalistId}-line2`}
          value={line2}
          onChange={(event) => setLine2(event.target.value)}
          placeholder="12th Main, near the park"
          maxLength={140}
          className={inputClass}
          autoComplete="address-line2"
        />
      </div>

      <div className="grid gap-3.5 sm:grid-cols-2">
        <div>
          <label htmlFor={`${datalistId}-area`} className="mb-1 block text-xs font-bold uppercase tracking-wide text-slate-500">
            Locality
          </label>
          <input
            id={`${datalistId}-area`}
            list={datalistId}
            value={area}
            onChange={(event) => {
              const nextArea = event.target.value;
              setArea(nextArea);
              const match = activeCity?.areas.find(
                (item) => item.name.toLowerCase() === nextArea.trim().toLowerCase(),
              );
              if (match) setPincode(match.pincode);
            }}
            placeholder="Indiranagar"
            maxLength={80}
            className={inputClass}
            autoComplete="address-level3"
          />
          <datalist id={datalistId}>
            {activeCity?.areas.map((item) => (
              <option key={item.name} value={item.name} />
            ))}
          </datalist>
        </div>
        <div>
          <label htmlFor={`${datalistId}-pincode`} className="mb-1 block text-xs font-bold uppercase tracking-wide text-slate-500">
            Pincode
          </label>
          <input
            id={`${datalistId}-pincode`}
            value={pincode}
            onChange={(event) => setPincode(event.target.value.replace(/[^0-9]/g, "").slice(0, 6))}
            placeholder="560038"
            inputMode="numeric"
            maxLength={6}
            className={inputClass}
            autoComplete="postal-code"
          />
        </div>
      </div>

      <label className="flex cursor-pointer items-center gap-2.5 text-sm font-medium text-slate-700">
        <input
          type="checkbox"
          checked={isDefault}
          onChange={(event) => setIsDefault(event.target.checked)}
          className="h-4 w-4 accent-[#ff5200]"
        />
        Make this my default delivery address
      </label>

      {error && (
        <p role="alert" className="rounded-xl bg-rose-50 px-3.5 py-2.5 text-sm font-semibold text-rose-700">
          {error}
        </p>
      )}

      <div className="flex flex-wrap items-center gap-2.5 pt-1">
        <button
          type="submit"
          disabled={submitting}
          className="min-h-[44px] rounded-xl bg-swiggy px-5 text-sm font-bold text-white transition hover:bg-swiggy-dark disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
        >
          {submitting ? "Saving…" : submitLabel}
        </button>
        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            disabled={submitting}
            className="min-h-[44px] rounded-xl border border-slate-300 px-4 text-sm font-semibold text-slate-600 transition hover:border-slate-400 disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy"
          >
            Cancel
          </button>
        )}
      </div>
    </form>
  );
}

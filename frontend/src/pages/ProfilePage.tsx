import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AddressForm } from "../components/AddressForm";
import { CheckIcon, ChevronIcon, PinIcon, TagIcon } from "../components/Icons";
import { useApp } from "../state/AppContext";
import type { Address, Language } from "../types";

const inputClass =
  "h-11 w-full rounded-xl border border-[#d3d5df] bg-white px-3.5 text-sm font-medium text-ink outline-none transition placeholder:font-normal placeholder:text-smoke focus:border-swiggy focus:ring-2 focus:ring-swiggy/15";

const UI_LANGUAGES: { value: Language; label: string }[] = [
  { value: "en", label: "English" },
  { value: "hi", label: "हिंदी (Hindi)" },
  { value: "kn", label: "ಕನ್ನಡ (Kannada)" },
];

function fullAddress(address: Address): string {
  return [address.line1, address.line2, address.area, address.city, address.pincode]
    .filter(Boolean)
    .join(", ");
}

export function ProfilePage() {
  const {
    user,
    addresses,
    location,
    updateProfile,
    addAddress,
    updateAddress,
    deleteAddress,
    updateLocation,
  } = useApp();

  const [name, setName] = useState(user?.name ?? "");
  const [phone, setPhone] = useState(user?.phone ?? "");
  const [language, setLanguage] = useState<Language>(
    user?.preferred_language === "hi" || user?.preferred_language === "kn"
      ? user.preferred_language
      : "en",
  );
  const [savingProfile, setSavingProfile] = useState(false);
  const [profileError, setProfileError] = useState<string | null>(null);
  const [profileNotice, setProfileNotice] = useState<string | null>(null);

  const [addOpen, setAddOpen] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const [addressBusy, setAddressBusy] = useState<string | null>(null);
  const [addressError, setAddressError] = useState<string | null>(null);
  const [addressNotice, setAddressNotice] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    setName(user.name);
    setPhone(user.phone);
    setLanguage(
      user.preferred_language === "hi" || user.preferred_language === "kn"
        ? user.preferred_language
        : "en",
    );
  }, [user]);

  if (!user) return null;

  const initials = user.name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part.charAt(0).toUpperCase())
    .join("");

  const handleProfileSave = async (event: React.FormEvent) => {
    event.preventDefault();
    setProfileError(null);
    setProfileNotice(null);
    const cleanName = name.trim().replace(/\s+/g, " ");
    if (cleanName.length < 2) {
      setProfileError("Name must be at least 2 characters.");
      return;
    }
    if (!/^\+?[0-9\s-]{10,16}$/.test(phone.trim())) {
      setProfileError("Enter a valid phone number with 10 to 13 digits.");
      return;
    }
    setSavingProfile(true);
    try {
      const updated = await updateProfile({
        name: cleanName,
        phone: phone.trim(),
        preferred_language: language,
      });
      setName(updated.name);
      setPhone(updated.phone);
      setProfileNotice("Profile updated. Your greeting and checkout details now use these values.");
    } catch (err) {
      setProfileError(err instanceof Error ? err.message : "Could not update your profile.");
    } finally {
      setSavingProfile(false);
    }
  };

  const handleAddAddress = async (payload: Omit<Address, "id">) => {
    setAddressError(null);
    setAddressNotice(null);
    const before = new Set(addresses.map((address) => address.id));
    const updated = await addAddress(payload);
    const created =
      updated.addresses.find((address) => !before.has(address.id)) ??
      updated.addresses[updated.addresses.length - 1];
    if (created && payload.is_default) {
      await updateLocation({ addressId: created.id });
    }
    setAddOpen(false);
    setAddressNotice("Delivery address added.");
  };

  const handleUpdateAddress = async (addressId: string, payload: Omit<Address, "id">) => {
    setAddressError(null);
    setAddressNotice(null);
    await updateAddress(addressId, payload);
    setEditingId(null);
    setAddressNotice("Delivery address updated.");
  };

  const handleSetDefault = async (addressId: string) => {
    setAddressBusy(addressId);
    setAddressError(null);
    setAddressNotice(null);
    try {
      await updateAddress(addressId, { is_default: true });
      setAddressNotice("Default delivery address updated.");
    } catch (err) {
      setAddressError(err instanceof Error ? err.message : "Could not update the default address.");
    } finally {
      setAddressBusy(null);
    }
  };

  const handleDelete = async (addressId: string) => {
    setAddressBusy(addressId);
    setAddressError(null);
    setAddressNotice(null);
    try {
      await deleteAddress(addressId);
      setConfirmDeleteId(null);
      setEditingId((current) => (current === addressId ? null : current));
      setAddressNotice("Delivery address removed.");
    } catch (err) {
      setAddressError(err instanceof Error ? err.message : "Could not delete this address.");
    } finally {
      setAddressBusy(null);
    }
  };

  return (
    <div className="mx-auto max-w-5xl px-4 pb-44 pt-6">
      <Link
        to="/"
        className="inline-flex min-h-[40px] items-center gap-1 rounded-full px-2 text-sm font-semibold text-smoke transition hover:text-swiggy focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy"
      >
        <ChevronIcon width={17} height={17} className="rotate-90" aria-hidden /> Back to restaurants
      </Link>

      <header className="mt-2 flex flex-wrap items-center gap-4 rounded-3xl border border-orange-100 bg-gradient-to-r from-orange-50 via-white to-white p-5 shadow-card sm:p-6">
        <span
          className="flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl bg-swiggy text-2xl font-extrabold text-white shadow-[0_6px_18px_rgba(255,82,0,0.3)]"
          aria-hidden
        >
          {initials || "Z"}
        </span>
        <div className="min-w-0">
          <p className="text-xs font-bold uppercase tracking-widest text-swiggy">Your Zaika account</p>
          <h1 className="mt-0.5 truncate text-2xl font-extrabold tracking-tight text-ink">{user.name}</h1>
          <p className="mt-0.5 text-sm text-smoke">
            {user.phone || "Add a phone number"} · Deliveries in {location.city}
          </p>
        </div>
        <div className="ml-auto flex flex-wrap gap-2">
          <Link
            to="/offers"
            className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-swiggy/40 bg-white px-3.5 text-xs font-bold text-swiggy-dark transition hover:border-swiggy focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy"
          >
            <TagIcon width={15} height={15} aria-hidden /> View offers
          </Link>
        </div>
      </header>

      <div className="mt-5 grid gap-5 lg:grid-cols-[360px_1fr]">
        {/* profile form */}
        <section aria-label="Profile details" className="h-fit rounded-3xl border border-slate-200 bg-white p-5 shadow-card">
          <h2 className="text-base font-extrabold text-slate-900">Profile details</h2>
          <p className="mt-1 text-xs text-slate-500">
            Change how Zaika greets you and which language the assistant speaks.
          </p>
          <form onSubmit={handleProfileSave} className="mt-4 space-y-3.5" noValidate>
            <div>
              <label htmlFor="profile-name" className="mb-1 block text-xs font-bold uppercase tracking-wide text-slate-500">
                Full name
              </label>
              <input
                id="profile-name"
                value={name}
                onChange={(event) => {
                  setName(event.target.value);
                  setProfileError(null);
                  setProfileNotice(null);
                }}
                maxLength={60}
                autoComplete="name"
                className={inputClass}
                placeholder="Divya"
              />
            </div>
            <div>
              <label htmlFor="profile-phone" className="mb-1 block text-xs font-bold uppercase tracking-wide text-slate-500">
                Phone number
              </label>
              <input
                id="profile-phone"
                value={phone}
                onChange={(event) => {
                  setPhone(event.target.value);
                  setProfileError(null);
                  setProfileNotice(null);
                }}
                inputMode="tel"
                autoComplete="tel"
                className={inputClass}
                placeholder="+91 98765 43210"
              />
            </div>
            <div>
              <label htmlFor="profile-language" className="mb-1 block text-xs font-bold uppercase tracking-wide text-slate-500">
                Preferred language
              </label>
              <select
                id="profile-language"
                value={language}
                onChange={(event) => {
                  setLanguage(event.target.value as Language);
                  setProfileError(null);
                  setProfileNotice(null);
                }}
                className={inputClass}
              >
                {UI_LANGUAGES.map((item) => (
                  <option key={item.value} value={item.value}>
                    {item.label}
                  </option>
                ))}
              </select>
              <p className="mt-1 text-xs text-slate-500">
                The voice assistant switches to this language across the app.
              </p>
            </div>

            {profileError && (
              <p role="alert" className="rounded-xl bg-rose-50 px-3.5 py-2.5 text-sm font-semibold text-rose-700">
                {profileError}
              </p>
            )}
            {profileNotice && (
              <p role="status" className="flex items-start gap-1.5 rounded-xl bg-emerald-50 px-3.5 py-2.5 text-sm font-semibold text-emerald-700">
                <CheckIcon width={16} height={16} className="mt-0.5 shrink-0" aria-hidden />
                {profileNotice}
              </p>
            )}

            <button
              type="submit"
              disabled={savingProfile}
              className="min-h-[46px] w-full rounded-xl bg-swiggy px-5 text-sm font-extrabold text-white transition hover:bg-swiggy-dark disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
            >
              {savingProfile ? "Saving…" : "Save profile"}
            </button>
          </form>
        </section>

        {/* addresses */}
        <section id="addresses" aria-label="Saved delivery addresses" className="rounded-3xl border border-slate-200 bg-white p-5 shadow-card">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-extrabold text-slate-900">Saved addresses</h2>
              <p className="mt-0.5 text-xs text-slate-500">
                {addresses.length} saved · managing deliveries across {new Set(addresses.map((a) => a.city)).size} cities
              </p>
            </div>
            {!addOpen && (
              <button
                type="button"
                onClick={() => {
                  setAddOpen(true);
                  setEditingId(null);
                  setAddressError(null);
                  setAddressNotice(null);
                }}
                className="min-h-[40px] rounded-xl border border-swiggy/40 bg-swiggy-light px-3.5 text-xs font-bold text-swiggy-dark transition hover:border-swiggy focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy"
              >
                Add new address
              </button>
            )}
          </div>

          {addOpen && (
            <div className="mt-4 rounded-2xl border border-dashed border-orange-300 bg-orange-50/30 p-4">
              <h3 className="mb-3 text-sm font-extrabold text-slate-900">Add a delivery address</h3>
              <AddressForm
                defaultCity={location.city}
                submitLabel="Save address"
                onSubmit={handleAddAddress}
                onCancel={() => setAddOpen(false)}
              />
            </div>
          )}

          {addressError && (
            <p role="alert" className="mt-3 rounded-xl bg-rose-50 px-3.5 py-2.5 text-sm font-semibold text-rose-700">
              {addressError}
            </p>
          )}
          {addressNotice && (
            <p role="status" className="mt-3 flex items-start gap-1.5 rounded-xl bg-emerald-50 px-3.5 py-2.5 text-sm font-semibold text-emerald-700">
              <CheckIcon width={16} height={16} className="mt-0.5 shrink-0" aria-hidden />
              {addressNotice}
            </p>
          )}

          <div className="mt-4 space-y-3">
            {addresses.map((address) => {
              const editing = editingId === address.id;
              const isCurrent = location.address_id === address.id;
              const busy = addressBusy === address.id;
              return (
                <article
                  key={address.id}
                  className={`rounded-2xl border p-4 transition ${
                    isCurrent ? "border-swiggy/60 bg-swiggy-light/30" : "border-slate-200"
                  }`}
                >
                  {editing ? (
                    <>
                      <h3 className="mb-3 text-sm font-extrabold text-slate-900">Edit {address.label}</h3>
                      <AddressForm
                        key={address.id}
                        initial={address}
                        submitLabel="Save changes"
                        onSubmit={(payload) => handleUpdateAddress(address.id, payload)}
                        onCancel={() => setEditingId(null)}
                      />
                    </>
                  ) : (
                    <>
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div className="flex min-w-0 items-start gap-2.5">
                          <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-orange-50 text-swiggy" aria-hidden>
                            <PinIcon width={18} height={18} />
                          </span>
                          <div className="min-w-0">
                            <h3 className="text-sm font-extrabold text-slate-900">
                              {address.label}
                              {address.is_default && (
                                <span className="ml-2 rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-emerald-700">
                                  Default
                                </span>
                              )}
                              {isCurrent && (
                                <span className="ml-2 rounded-full bg-orange-100 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-swiggy-dark">
                                  Delivering here
                                </span>
                              )}
                            </h3>
                            <p className="mt-1 text-sm leading-relaxed text-slate-600">{fullAddress(address)}</p>
                          </div>
                        </div>
                      </div>

                      <div className="mt-3 flex flex-wrap items-center gap-2">
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => {
                            setEditingId(address.id);
                            setAddOpen(false);
                            setConfirmDeleteId(null);
                            setAddressError(null);
                            setAddressNotice(null);
                          }}
                          className="min-h-[38px] rounded-lg border border-slate-200 px-3 text-xs font-bold text-slate-700 transition hover:border-swiggy hover:text-swiggy disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy"
                        >
                          Edit
                        </button>
                        {!address.is_default && (
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() => void handleSetDefault(address.id)}
                            className="min-h-[38px] rounded-lg border border-slate-200 px-3 text-xs font-bold text-slate-700 transition hover:border-swiggy hover:text-swiggy disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy"
                          >
                            Set as default
                          </button>
                        )}
                        {confirmDeleteId === address.id ? (
                          <span className="inline-flex items-center gap-1.5 rounded-lg bg-rose-50 px-2 py-1 text-xs font-semibold text-rose-700">
                            Delete this address?
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() => void handleDelete(address.id)}
                              className="min-h-[34px] rounded-md bg-rose-600 px-2.5 font-bold text-white transition hover:bg-rose-700 disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-rose-600"
                            >
                              {busy ? "Deleting…" : "Confirm"}
                            </button>
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() => setConfirmDeleteId(null)}
                              className="min-h-[34px] rounded-md px-2 font-bold text-rose-700 hover:bg-rose-100 disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-rose-600"
                            >
                              Cancel
                            </button>
                          </span>
                        ) : (
                          <button
                            type="button"
                            disabled={busy || addresses.length <= 1}
                            onClick={() => setConfirmDeleteId(address.id)}
                            title={addresses.length <= 1 ? "Keep at least one saved address" : undefined}
                            className="min-h-[38px] rounded-lg px-3 text-xs font-bold text-slate-500 transition hover:bg-rose-50 hover:text-rose-700 disabled:cursor-not-allowed disabled:opacity-40 focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy"
                          >
                            Delete
                          </button>
                        )}
                      </div>
                    </>
                  )}
                </article>
              );
            })}
          </div>
        </section>
      </div>
    </div>
  );
}

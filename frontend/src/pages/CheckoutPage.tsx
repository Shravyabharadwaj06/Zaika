import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AddressForm } from "../components/AddressForm";
import { BillBreakdown } from "../components/BillBreakdown";
import { CouponBox } from "../components/CouponBox";
import { CardIcon, CashIcon, PinIcon, ReceiptIcon } from "../components/Icons";
import { useApp } from "../state/AppContext";
import type { Address } from "../types";

type PaymentMode = "upi" | "cod";

export function CheckoutPage() {
  const {
    cart,
    bill,
    addresses,
    location,
    placeOrder,
    addAddress,
    updateLocation,
    highlight,
  } = useApp();
  const navigate = useNavigate();
  const lines = cart?.lines ?? [];

  const [payment, setPayment] = useState<PaymentMode | null>(null);
  const [addressId, setAddressId] = useState<string>("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showAddForm, setShowAddForm] = useState(false);

  const cityAddresses = useMemo(
    () => addresses.filter((address) => address.city.toLowerCase() === location.city.toLowerCase()),
    [addresses, location.city],
  );

  useEffect(() => {
    const ids = cityAddresses.map((address) => address.id);
    const preferred =
      cityAddresses.find((address) => address.id === location.address_id) ??
      cityAddresses.find((address) => address.is_default) ??
      cityAddresses[0];
    setAddressId((current) => (ids.includes(current) ? current : preferred?.id ?? ""));
  }, [cityAddresses, location.address_id]);

  const selectAddress = async (id: string) => {
    setAddressId(id);
    setError(null);
    try {
      await updateLocation({ addressId: id });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not switch delivery address.");
    }
  };

  const handleAddAddress = async (payload: Omit<Address, "id">) => {
    const before = new Set(addresses.map((address) => address.id));
    const updated = await addAddress(payload);
    const created =
      updated.addresses.find((address) => !before.has(address.id)) ??
      updated.addresses[updated.addresses.length - 1];
    if (created) {
      await updateLocation({ addressId: created.id });
      setAddressId(created.id);
    }
    setShowAddForm(false);
    setError(null);
  };

  const onSubmit = async () => {
    if (!payment) {
      setError("Choose UPI or cash on delivery first.");
      return;
    }
    if (!addressId) {
      setError(`Add a delivery address in ${location.city} before placing the order.`);
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const order = await placeOrder(payment, addressId);
      navigate(`/tracking/${order.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not place the order. Please try again.");
    } finally {
      setSubmitting(false);
    }
  };

  if (lines.length === 0) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-14 text-center">
        <span className="mx-auto flex h-16 w-16 items-center justify-center rounded-3xl bg-orange-50 text-swiggy" aria-hidden>
          <ReceiptIcon width={30} height={30} />
        </span>
        <h1 className="mt-3 text-xl font-extrabold text-slate-900">Nothing to check out</h1>
        <p className="mt-1 text-sm text-slate-500">Add a dish first — by tapping, or just tell Zaika.</p>
        <Link
          to="/"
          className="mt-5 inline-flex min-h-[48px] items-center rounded-full bg-swiggy px-6 font-bold text-white hover:bg-swiggy-dark focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
        >
          Browse restaurants
        </Link>
      </div>
    );
  }

  const formOpen = showAddForm || cityAddresses.length === 0;

  return (
    <div className="mx-auto max-w-5xl px-4 pb-44 pt-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-slate-900">Checkout</h1>
          <p className="mt-1 text-sm text-slate-500">
            Confirm the address, pick how you want to pay and review every charge before placing the order.
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full border border-orange-200 bg-orange-50 px-3 py-1.5 text-xs font-bold text-swiggy-dark">
          <PinIcon width={14} height={14} aria-hidden />
          Delivering in {location.area || location.city}, {location.city}
        </span>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-[1fr_340px]">
        <div className="space-y-5">
          {/* address */}
          <section aria-label="Delivery address" className="rounded-3xl border border-slate-200 bg-white p-5 shadow-card">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-base font-extrabold text-slate-900">Delivery address</h2>
                <p className="mt-0.5 text-xs text-slate-500">
                  Saved addresses in {location.city}. Switch city from the location picker in the header.
                </p>
              </div>
              {cityAddresses.length > 0 && !formOpen && (
                <button
                  type="button"
                  onClick={() => setShowAddForm(true)}
                  className="min-h-[38px] rounded-xl border border-swiggy/40 bg-swiggy-light px-3.5 text-xs font-bold text-swiggy-dark transition hover:border-swiggy focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy"
                >
                  Add new address
                </button>
              )}
            </div>

            {cityAddresses.length > 0 && (
              <div className="mt-3 space-y-2.5" role="radiogroup" aria-label="Choose delivery address">
                {cityAddresses.map((address) => {
                  const selected = addressId === address.id;
                  return (
                    <label
                      key={address.id}
                      className={`flex cursor-pointer items-start gap-3 rounded-2xl border p-4 transition ${
                        selected
                          ? "border-swiggy bg-swiggy-light/60 ring-2 ring-swiggy/25"
                          : "border-slate-200 hover:border-orange-200"
                      }`}
                    >
                      <input
                        type="radio"
                        name="address"
                        value={address.id}
                        checked={selected}
                        onChange={() => void selectAddress(address.id)}
                        className="mt-1 h-5 w-5 accent-[#ff5200]"
                      />
                      <span className="text-sm">
                        <span className="font-bold text-slate-900">
                          {address.label}
                          {address.is_default && (
                            <span className="ml-2 rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-emerald-700">
                              Default
                            </span>
                          )}
                        </span>
                        <span className="mt-1 block leading-relaxed text-slate-600">
                          {[address.line1, address.line2, address.area, address.city, address.pincode]
                            .filter(Boolean)
                            .join(", ")}
                        </span>
                      </span>
                    </label>
                  );
                })}
              </div>
            )}

            {cityAddresses.length === 0 && (
              <p className="mt-3 rounded-2xl border border-orange-200 bg-orange-50 px-4 py-3 text-sm text-orange-900">
                You do not have a saved address in {location.city} yet. Add one below to order from this location.
              </p>
            )}

            {formOpen && (
              <div className="mt-4 rounded-2xl border border-dashed border-orange-300 bg-orange-50/30 p-4">
                <h3 className="text-sm font-extrabold text-slate-900">
                  Add a delivery address in {location.city}
                </h3>
                <div className="mt-3">
                  <AddressForm
                    key={location.city}
                    defaultCity={location.city}
                    submitLabel="Save & deliver here"
                    onSubmit={handleAddAddress}
                    onCancel={cityAddresses.length > 0 ? () => setShowAddForm(false) : undefined}
                  />
                </div>
              </div>
            )}
          </section>

          {/* payment */}
          <section aria-label="Payment method" className="rounded-3xl border border-slate-200 bg-white p-5 shadow-card">
            <h2 className="text-base font-extrabold text-slate-900">How would you like to pay?</h2>
            <p className="mt-1 text-xs text-slate-500">
              Demo payments only — UPI is simulated and never charges you. Cash on delivery needs no payment now.
            </p>
            <div className="mt-3 grid gap-3 sm:grid-cols-2" role="radiogroup" aria-label="Payment method">
              {(
                [
                  { value: "upi", title: "UPI", sub: "GPay · PhonePe · Paytm (demo)", icon: CardIcon },
                  { value: "cod", title: "Cash on Delivery", sub: "Pay the rider in cash", icon: CashIcon },
                ] as { value: PaymentMode; title: string; sub: string; icon: typeof CardIcon }[]
              ).map((option) => {
                const selected = payment === option.value;
                const Icon = option.icon;
                return (
                  <label
                    key={option.value}
                    className={`flex cursor-pointer items-center gap-3 rounded-2xl border p-4 transition ${
                      selected
                        ? "border-swiggy bg-swiggy-light/60 ring-2 ring-swiggy/25"
                        : "border-slate-200 hover:border-orange-200"
                    }`}
                  >
                    <input
                      type="radio"
                      name="payment"
                      value={option.value}
                      checked={selected}
                      onChange={() => setPayment(option.value)}
                      className="h-5 w-5 accent-[#ff5200]"
                    />
                    <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-orange-50 text-swiggy" aria-hidden>
                      <Icon width={22} height={22} />
                    </span>
                    <span>
                      <span className="block text-sm font-bold text-slate-900">{option.title}</span>
                      <span className="block text-xs text-slate-500">{option.sub}</span>
                    </span>
                  </label>
                );
              })}
            </div>
          </section>

          {/* items */}
          <section aria-label="Order items" className="rounded-3xl border border-slate-200 bg-white p-5 shadow-card">
            <h2 className="mb-3 text-base font-extrabold text-slate-900">
              {cart?.restaurant_name ? `From ${cart.restaurant_name}` : "Your items"}
            </h2>
            <ul className="divide-y divide-slate-100">
              {lines.map((line) => (
                <li key={line.item_id} className="flex items-center justify-between gap-3 py-2.5 text-sm">
                  <span className="text-slate-700">
                    <span className="font-semibold">{line.quantity} ×</span> {line.name}
                  </span>
                  <span className="font-semibold tabular-nums text-slate-900">
                    ₹{Math.round(line.price * line.quantity)}
                  </span>
                </li>
              ))}
            </ul>
          </section>
        </div>

        <aside className="space-y-4">
          <CouponBox />
          <BillBreakdown bill={bill} highlight={highlight?.target === "bill"} />
          {error && (
            <p role="alert" className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">
              {error}
            </p>
          )}
          <button
            type="button"
            onClick={() => void onSubmit()}
            disabled={submitting || !payment || !addressId}
            className="flex min-h-[54px] w-full items-center justify-center rounded-2xl bg-swiggy px-6 text-base font-extrabold text-white shadow-lg transition hover:bg-swiggy-dark disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
          >
            {submitting
              ? "Placing order…"
              : !addressId
                ? `Add an address in ${location.city}`
                : payment
                  ? `Place order · ₹${Math.round(bill?.total ?? 0)}`
                  : "Choose a payment method"}
          </button>
          <Link
            to="/cart"
            className="block text-center text-sm font-semibold text-swiggy hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy"
          >
            ← Back to cart
          </Link>
          <p className="rounded-2xl bg-orange-50 px-3.5 py-2.5 text-xs leading-relaxed text-orange-800">
            By voice: Zaika always reads the full bill and asks for an explicit “yes” before placing an order.
          </p>
        </aside>
      </div>
    </div>
  );
}

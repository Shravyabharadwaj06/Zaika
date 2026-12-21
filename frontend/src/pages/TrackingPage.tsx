import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { BillBreakdown } from "../components/BillBreakdown";
import { CheckIcon, ScooterIcon } from "../components/Icons";
import { useApp } from "../state/AppContext";
import type { Order } from "../types";

const STEPS: { code: string; title: string; hint: string }[] = [
  { code: "confirmed", title: "Order confirmed", hint: "The restaurant has accepted your order" },
  { code: "preparing", title: "Being prepared", hint: "Your food is being freshly cooked" },
  { code: "out_for_delivery", title: "Out for delivery", hint: "The rider is on the way to you" },
  { code: "delivered", title: "Delivered", hint: "Enjoy your meal!" },
];

function formatTime(iso: string | null): string {
  if (!iso) return "";
  try {
    return new Date(iso).toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" });
  } catch {
    return "";
  }
}

export function TrackingPage() {
  const { orderId } = useParams();
  const { lastOrderId, trackOrder } = useApp();
  const activeId = orderId || lastOrderId || "";
  const [order, setOrder] = useState<Order | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const timerRef = useRef<number | null>(null);

  useEffect(() => {
    let cancelled = false;
    setOrder(null);
    setError(null);
    setLoading(true);
    if (!activeId) {
      setLoading(false);
      return;
    }

    const poll = async () => {
      try {
        const next = await trackOrder(activeId);
        if (cancelled) return;
        setOrder(next);
        setError(null);
      } catch (err) {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : "Could not load the order");
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    void poll();
    timerRef.current = window.setInterval(() => {
      if (!cancelled) void poll();
    }, 3000);

    return () => {
      cancelled = true;
      if (timerRef.current) window.clearInterval(timerRef.current);
    };
  }, [activeId, trackOrder]);

  // stop polling once delivered
  useEffect(() => {
    if (order?.status === "delivered" && timerRef.current) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }, [order?.status]);

  if (loading && !order) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-10" aria-busy="true">
        <div className="h-40 animate-pulse rounded-3xl bg-slate-200/70" />
        <div className="mt-5 h-64 animate-pulse rounded-3xl bg-slate-200/60" />
      </div>
    );
  }

  if (!activeId || (!order && error)) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-14 text-center">
        <span className="mx-auto flex h-16 w-16 items-center justify-center rounded-3xl bg-orange-50 text-swiggy" aria-hidden>
          <ScooterIcon width={30} height={30} />
        </span>
        <h1 className="mt-3 text-xl font-extrabold text-slate-900">
          {activeId ? "We could not find that order" : "No active order yet"}
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          {activeId
            ? error ?? "The order may be from an older backend session."
            : "Place an order by voice or tap through to checkout, then its live status appears here."}
        </p>
        <Link
          to="/"
          className="mt-5 inline-flex min-h-[48px] items-center rounded-full bg-swiggy px-6 font-bold text-white hover:bg-swiggy-dark focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
        >
          Order something
        </Link>
      </div>
    );
  }

  if (!order) return null;

  const steps = STEPS.map((step) => {
    const entry = order.tracking.find((item) => item.code === step.code);
    return { ...step, at: entry?.at ?? null, reached: Boolean(entry?.at) };
  });
  const currentIndex = Math.max(
    0,
    steps.reduce((latest, step, index) => (step.reached ? index : latest), 0),
  );
  const delivered = order.status === "delivered";
  const paymentLabel = order.payment_mode === "upi" ? "UPI (demo)" : "Cash on Delivery";
  const addressText = [
    order.address.line1,
    order.address.line2,
    order.address.area,
    order.address.city,
    order.address.pincode,
  ]
    .filter(Boolean)
    .join(", ");

  return (
    <div className="mx-auto max-w-4xl px-4 pb-44 pt-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-bold uppercase tracking-widest text-swiggy">Order {order.id}</p>
          <h1 className="mt-1 text-2xl font-extrabold tracking-tight text-slate-900">
            {delivered ? "Delivered — enjoy!" : `Arriving in about ${order.eta_minutes} min`}
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            {order.restaurant_name} · placed {formatTime(order.placed_at)}
          </p>
        </div>
        <span
          className={`rounded-full px-4 py-2 text-sm font-extrabold ${
            delivered ? "bg-emerald-100 text-emerald-800" : "bg-swiggy-light text-swiggy-dark"
          }`}
          aria-live="polite"
        >
          {delivered ? (
            <span className="inline-flex items-center gap-1.5">
              <CheckIcon width={15} height={15} /> Delivered
            </span>
          ) : (
            `ETA ${order.eta_minutes} min`
          )}
        </span>
      </div>

      {/* live status */}
      <section
        aria-label="Order progress"
        className="mt-5 rounded-3xl border border-orange-100 bg-white p-5 shadow-card sm:p-6"
      >
        <ol className="space-y-1">
          {steps.map((step, index) => {
            const isCurrent = index === currentIndex && !delivered;
            return (
              <li key={step.code} className="flex gap-3.5">
                <div className="flex flex-col items-center">
                  <span
                    className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full border-2 text-sm font-extrabold transition ${
                      step.reached
                        ? "border-emerald-500 bg-emerald-500 text-white"
                        : "border-slate-200 bg-white text-slate-300"
                    } ${isCurrent ? "ring-4 ring-swiggy/25" : ""}`}
                    aria-hidden
                  >
                    {step.reached ? <CheckIcon width={16} height={16} /> : index + 1}
                  </span>
                  {index < steps.length - 1 && (
                    <span
                      className={`my-1 w-1 flex-1 rounded-full ${
                        steps[index + 1].reached ? "bg-emerald-400" : "bg-slate-200"
                      }`}
                      aria-hidden
                    />
                  )}
                </div>
                <div className={`pb-6 ${index === steps.length - 1 ? "pb-0" : ""}`}>
                  <p
                    className={`text-[15px] font-bold ${
                      step.reached ? "text-slate-900" : "text-slate-400"
                    }`}
                  >
                    {step.title}
                    {isCurrent && (
                      <span className="ml-2 rounded-full bg-swiggy px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-white">
                        Now
                      </span>
                    )}
                  </p>
                  <p className="text-xs text-slate-500">
                    {step.hint}
                    {step.at ? ` · ${formatTime(step.at)}` : ""}
                  </p>
                </div>
              </li>
            );
          })}
        </ol>
        <p className="mt-2 rounded-2xl bg-slate-50 px-3.5 py-2 text-xs text-slate-500">
          Demo status advances every 30 seconds. Ask the mic “where is my order?” any time — Zaika reads the
          latest status aloud.
        </p>
      </section>

      <div className="mt-5 grid gap-5 lg:grid-cols-[1fr_320px]">
        <div className="space-y-5">
          <section
            aria-label="Items in this order"
            className="rounded-3xl border border-slate-200 bg-white p-5 shadow-card"
          >
            <h2 className="mb-3 text-base font-extrabold text-slate-900">Items</h2>
            <ul className="divide-y divide-slate-100">
              {order.items.map((line) => (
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

          <section
            aria-label="Delivery details"
            className="rounded-3xl border border-slate-200 bg-white p-5 shadow-card"
          >
            <h2 className="text-base font-extrabold text-slate-900">Delivery details</h2>
            <dl className="mt-3 space-y-3 text-sm">
              <div>
                <dt className="text-xs font-bold uppercase tracking-wide text-slate-400">Address</dt>
                <dd className="mt-0.5 leading-relaxed text-slate-700">
                  <span className="font-semibold">{order.address.label}:</span> {addressText}
                </dd>
              </div>
              <div>
                <dt className="text-xs font-bold uppercase tracking-wide text-slate-400">Payment</dt>
                <dd className="mt-0.5 font-semibold text-slate-700">{paymentLabel}</dd>
              </div>
            </dl>
          </section>
        </div>

        <aside className="space-y-4">
          <BillBreakdown bill={order.bill} />
          <Link
            to="/"
            className="flex min-h-[48px] w-full items-center justify-center rounded-2xl bg-swiggy px-5 font-bold text-white hover:bg-swiggy-dark focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
          >
            Order something else
          </Link>
        </aside>
      </div>
    </div>
  );
}

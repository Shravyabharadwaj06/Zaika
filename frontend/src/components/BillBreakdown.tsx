import type { Bill } from "../types";

interface Props {
  bill: Bill | null | undefined;
  highlight?: boolean;
  compact?: boolean;
}

const FREE_DELIVERY_THRESHOLD = 499;

export function BillBreakdown({ bill, highlight = false, compact = false }: Props) {
  if (!bill || bill.lines.length === 0) {
    return (
      <p className="rounded-2xl bg-slate-50 px-4 py-3 text-sm text-slate-500">
        Your cart is empty — add a dish and the full bill appears here.
      </p>
    );
  }
  const gap = Math.max(0, FREE_DELIVERY_THRESHOLD - bill.subtotal);
  return (
    <section
      aria-label="Bill details"
      className={`rounded-2xl border bg-white p-4 transition ${
        highlight ? "border-swiggy ring-4 ring-swiggy/20" : "border-slate-200"
      }`}
    >
      {!compact && (
        <h2 className="mb-3 text-sm font-bold uppercase tracking-wide text-slate-500">Bill details</h2>
      )}
      <dl className="space-y-2 text-[15px]">
        {bill.lines.map((line) => {
          const isDiscount = line.key === "discount";
          const isFreeDelivery = line.key === "delivery" && bill.free_delivery;
          return (
            <div key={line.key} className="flex items-center justify-between gap-3">
              <dt
                className={
                  isDiscount || isFreeDelivery
                    ? "font-semibold text-emerald-700"
                    : "text-slate-600"
                }
              >
                {line.label}
                {isFreeDelivery && (
                  <span className="ml-2 text-xs text-slate-400 line-through">₹35</span>
                )}
              </dt>
              <dd
                className={
                  isDiscount || isFreeDelivery
                    ? "font-semibold tabular-nums text-emerald-700"
                    : "tabular-nums text-slate-800"
                }
              >
                {isDiscount
                  ? `-₹${Math.round(Math.abs(line.amount))}`
                  : line.amount === 0
                    ? "FREE"
                    : `₹${Math.round(line.amount)}`}
              </dd>
            </div>
          );
        })}
      </dl>
      {bill.discount > 0 && (
        <p className="mt-2 rounded-xl bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-700">
          You saved ₹{Math.round(bill.discount)} on this order{bill.offer_code ? ` with ${bill.offer_code}` : ""}.
        </p>
      )}
      <div className="mt-3 flex items-center justify-between border-t border-dashed border-slate-200 pt-3 text-base font-bold text-slate-900">
        <span>To pay</span>
        <span className="tabular-nums">₹{Math.round(bill.total)}</span>
      </div>
      {!bill.free_delivery && gap > 0 && (
        <p className="mt-2 text-xs text-slate-500">
          Add ₹{Math.ceil(gap)} more for free delivery. Taxes, packaging and platform fee are always shown
          before you confirm.
        </p>
      )}
    </section>
  );
}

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
        {bill.lines.map((line) => (
          <div key={line.key} className="flex items-center justify-between gap-3">
            <dt className={line.key === "delivery" && bill.free_delivery ? "font-semibold text-emerald-700" : "text-slate-600"}>
              {line.label}
              {line.key === "delivery" && bill.free_delivery && (
                <span className="ml-2 text-xs text-slate-400 line-through">₹35</span>
              )}
            </dt>
            <dd className={line.key === "delivery" && bill.free_delivery ? "font-semibold text-emerald-700" : "tabular-nums text-slate-800"}>
              {line.amount === 0 ? "FREE" : `₹${Math.round(line.amount)}`}
            </dd>
          </div>
        ))}
      </dl>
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

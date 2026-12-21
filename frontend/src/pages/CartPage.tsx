import { Link } from "react-router-dom";
import { BillBreakdown } from "../components/BillBreakdown";
import { CouponBox } from "../components/CouponBox";
import { CartIcon, MicIcon } from "../components/Icons";
import { useApp } from "../state/AppContext";

export function CartPage() {
  const { cart, bill, updateQuantity, removeItem, clearCart, cartBusy, highlight } = useApp();
  const lines = cart?.lines ?? [];

  return (
    <div className="mx-auto max-w-5xl px-4 pb-44 pt-6">
      <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-slate-900">Your cart</h1>
          <p className="mt-1 text-sm text-slate-500">
            {cart?.restaurant_name ? `From ${cart.restaurant_name} · ` : ""}
            {lines.length > 0 ? "Add or remove items — the voice assistant sees the same cart." : "Nothing here yet."}
          </p>
        </div>
        {lines.length > 0 && (
          <button
            type="button"
            disabled={cartBusy}
            onClick={() => void clearCart()}
            className="min-h-[44px] rounded-full border border-slate-300 px-4 text-sm font-semibold text-slate-600 hover:border-rose-300 hover:text-rose-600 disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
          >
            Clear cart
          </button>
        )}
      </div>

      {lines.length === 0 ? (
        <div className="rounded-3xl border border-dashed border-orange-200 bg-white px-6 py-14 text-center">
          <span className="mx-auto flex h-16 w-16 items-center justify-center rounded-3xl bg-orange-50 text-swiggy" aria-hidden>
            <CartIcon width={30} height={30} />
          </span>
          <h2 className="mt-3 text-xl font-extrabold text-slate-900">Your cart is empty</h2>
          <p className="mx-auto mt-1 max-w-md text-sm text-slate-500">
            Tap the mic and say something like “idli under 100”, or browse the restaurants.
          </p>
          <Link
            to="/"
            className="mt-5 inline-flex min-h-[48px] items-center rounded-full bg-swiggy px-6 font-bold text-white hover:bg-swiggy-dark focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
          >
            Browse restaurants
          </Link>
        </div>
      ) : (
        <div className="grid gap-5 lg:grid-cols-[1fr_340px]">
          <section aria-label="Cart items" className="space-y-3">
            {lines.map((line) => (
              <article
                key={line.item_id}
                className="flex flex-wrap items-center gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-card"
              >
                <span
                  className={`inline-flex h-5 w-5 shrink-0 items-center justify-center rounded border-2 ${
                    line.veg ? "border-veg text-veg" : "border-nonveg text-nonveg"
                  }`}
                  aria-label={line.veg ? "Vegetarian" : "Non-vegetarian"}
                  role="img"
                >
                  <span className="h-2.5 w-2.5 rounded-full bg-current" />
                </span>
                <div className="min-w-0 flex-1">
                  <h2 className="text-[15px] font-bold leading-snug text-slate-900">{line.name}</h2>
                  <p className="text-sm text-slate-500">
                    ₹{Math.round(line.price)} each · {line.restaurant_name}
                  </p>
                </div>
                <div
                  className="flex items-center gap-1 rounded-xl border-2 border-swiggy text-swiggy"
                  role="group"
                  aria-label={`Quantity of ${line.name}`}
                >
                  <button
                    type="button"
                    disabled={cartBusy}
                    onClick={() => void updateQuantity(line.item_id, line.quantity - 1)}
                    aria-label={`Decrease quantity of ${line.name}`}
                    className="flex h-11 w-11 items-center justify-center rounded-l-lg text-xl font-extrabold hover:bg-swiggy hover:text-white disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy"
                  >
                    −
                  </button>
                  <span className="min-w-7 text-center text-base font-extrabold tabular-nums" aria-live="polite">
                    {line.quantity}
                  </span>
                  <button
                    type="button"
                    disabled={cartBusy}
                    onClick={() => void updateQuantity(line.item_id, line.quantity + 1)}
                    aria-label={`Increase quantity of ${line.name}`}
                    className="flex h-11 w-11 items-center justify-center rounded-r-lg text-xl font-extrabold hover:bg-swiggy hover:text-white disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy"
                  >
                    +
                  </button>
                </div>
                <div className="flex w-full items-center justify-between gap-3 sm:w-auto sm:flex-col sm:items-end">
                  <span className="text-base font-extrabold tabular-nums text-slate-900">
                    ₹{Math.round(line.price * line.quantity)}
                  </span>
                  <button
                    type="button"
                    disabled={cartBusy}
                    onClick={() => void removeItem(line.item_id)}
                    className="min-h-[36px] rounded-lg px-2 text-xs font-semibold text-slate-400 hover:text-rose-600 disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy"
                    aria-label={`Remove ${line.name} from cart`}
                  >
                    Remove
                  </button>
                </div>
              </article>
            ))}
            <Link
              to="/"
              className="inline-flex min-h-[44px] items-center gap-1.5 rounded-full px-3 text-sm font-semibold text-swiggy hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-swiggy"
            >
              ← Add more items
            </Link>
          </section>

          <aside className="space-y-4">
            <CouponBox />
            <BillBreakdown bill={bill} highlight={highlight?.target === "bill"} />
            <Link
              to="/checkout"
              className="flex min-h-[52px] w-full items-center justify-center rounded-2xl bg-swiggy px-6 text-base font-extrabold text-white shadow-lg transition hover:bg-swiggy-dark focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-swiggy"
            >
              Proceed to checkout →
            </Link>
            <p className="flex items-start gap-2 rounded-2xl bg-orange-50 px-3.5 py-2.5 text-xs leading-relaxed text-orange-800">
              <MicIcon width={15} height={15} className="mt-0.5 shrink-0" aria-hidden />
              <span>
                You can also finish purely by voice: say “cash on delivery”, confirm the address, hear the full
                bill and say “yes”.
              </span>
            </p>
          </aside>
        </div>
      )}
    </div>
  );
}

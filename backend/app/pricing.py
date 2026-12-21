"""Transparent pricing: food cost + packaging + delivery + platform fee + GST."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from .config import get_settings
from .schemas import Bill, BillLine, CartLine, Offer

DEFAULT_FEES = {
    "currency": "INR",
    "delivery_fee": 35,
    "delivery_fee_free_above": 499,
    "platform_fee_pct": 3.0,
    "platform_fee_max": 25,
    "packaging_charge_per_item": 6,
    "gst_pct": 5.0,
    "rain_fee": 0,
}


@lru_cache(maxsize=1)
def load_fees() -> dict:
    path = Path(get_settings().data_dir) / "fees.json"
    try:
        data = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        data = {}
    merged = {**DEFAULT_FEES, **data}
    return merged


def _round(value: float) -> float:
    return float(round(value + 1e-9))


def _offer_discount(offer: Offer | None, subtotal: float) -> float:
    if offer is None or subtotal <= 0 or subtotal < float(offer.min_order or 0):
        return 0.0
    if offer.discount_type == "percent":
        raw = subtotal * float(offer.value) / 100.0
    else:
        raw = float(offer.value)
    if offer.max_discount is not None:
        raw = min(raw, float(offer.max_discount))
    raw = min(raw, subtotal)
    return _round(max(0.0, raw))


def compute_bill(lines: list[CartLine], offer: Offer | None = None) -> Bill:
    fees = load_fees()
    subtotal = _round(sum(line.price * line.quantity for line in lines))
    quantity = sum(line.quantity for line in lines)

    discount = _offer_discount(offer, subtotal) if lines else 0.0
    taxable = max(0.0, subtotal - discount)

    packaging = _round(fees["packaging_charge_per_item"] * quantity) if lines else 0.0
    free_threshold = float(fees.get("delivery_fee_free_above") or 0)
    free_delivery = bool(lines) and subtotal >= free_threshold
    delivery = 0.0 if (not lines or free_delivery) else float(fees["delivery_fee"])

    platform = 0.0
    if lines:
        platform = min(subtotal * float(fees["platform_fee_pct"]) / 100, float(fees["platform_fee_max"]))
        platform = _round(platform)

    gst = _round(taxable * float(fees["gst_pct"]) / 100) if lines else 0.0
    rain = float(fees.get("rain_fee") or 0)

    bill_lines: list[BillLine] = []
    if lines:
        bill_lines.append(BillLine(key="subtotal", label="Item total", amount=subtotal))
        if discount > 0 and offer is not None:
            bill_lines.append(
                BillLine(key="discount", label=f"Offer ({offer.code})", amount=-discount)
            )
        bill_lines.append(BillLine(key="packaging", label="Packaging charge", amount=packaging))
        bill_lines.append(
            BillLine(
                key="delivery",
                label="Delivery fee (FREE)" if free_delivery else "Delivery fee",
                amount=delivery,
            )
        )
        bill_lines.append(BillLine(key="platform", label="Platform fee", amount=platform))
        bill_lines.append(BillLine(key="gst", label=f"GST ({fees['gst_pct']:.0f}%)", amount=gst))
        if rain:
            bill_lines.append(BillLine(key="rain", label="Rain fee", amount=rain))

    total = _round(subtotal - discount + packaging + delivery + platform + gst + rain)
    return Bill(
        lines=bill_lines,
        subtotal=subtotal,
        discount=discount,
        offer_code=offer.code if discount > 0 and offer is not None else None,
        offer_title=offer.title if discount > 0 and offer is not None else None,
        packaging=packaging,
        delivery=delivery,
        platform=platform,
        gst=gst,
        total=total,
        free_delivery=free_delivery,
        currency=str(fees.get("currency", "INR")),
    )


def bill_to_speech(bill: Bill, language: str = "en") -> str:
    """Full, spoken price breakdown - never hide a charge from the user."""
    from .i18n import t

    if not bill.lines:
        return t("bill_empty", language)
    parts = [t("bill_item_total", language, amount=_money(bill.subtotal))]
    if bill.discount > 0:
        parts.append(
            t(
                "bill_discount",
                language,
                amount=_money(bill.discount),
                code=bill.offer_code or "offer",
            )
        )
    parts.extend(
        [
            t("bill_packaging", language, amount=_money(bill.packaging)),
            t("bill_delivery", language, amount=_money(bill.delivery)),
            t("bill_platform", language, amount=_money(bill.platform)),
            t("bill_gst", language, amount=_money(bill.gst)),
        ]
    )
    spoken = ", ".join(parts)
    total = t("bill_total", language, amount=_money(bill.total))
    return f"{spoken}. {total}"


def _money(value: float) -> str:
    return f"{int(round(value))}"

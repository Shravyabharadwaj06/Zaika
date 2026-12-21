"""Transparent pricing tests: every charge is explicit and adds up."""

from __future__ import annotations

from app.pricing import bill_to_speech, compute_bill
from app.schemas import CartLine, Offer


def line(price: float, quantity: int = 1, item_id: str = "x-01") -> CartLine:
    return CartLine(
        item_id=item_id, name="Test Dish", restaurant_id="r1", restaurant_name="Test Kitchen",
        price=price, quantity=quantity,
    )


def test_single_item_bill_breakdown():
    bill = compute_bill([line(60)])
    assert bill.subtotal == 60
    assert bill.packaging == 6
    assert bill.delivery == 35  # below free-delivery threshold
    assert bill.platform == 2  # 3% of 60 = 1.8 -> rounded
    assert bill.gst == 3  # 5% of 60
    assert bill.total == 60 + 6 + 35 + 2 + 3
    assert [entry.key for entry in bill.lines] == ["subtotal", "packaging", "delivery", "platform", "gst"]


def test_empty_bill_is_zero():
    bill = compute_bill([])
    assert bill.total == 0
    assert bill.lines == []


def test_free_delivery_above_threshold():
    bill = compute_bill([line(500)])
    assert bill.delivery == 0
    assert bill.free_delivery is True
    delivery_line = next(entry for entry in bill.lines if entry.key == "delivery")
    assert "FREE" in delivery_line.label


def test_platform_fee_is_capped():
    bill = compute_bill([line(2000)])
    assert bill.platform == 25  # 3% would be 60, capped at 25
    assert bill.gst == 100


def test_quantity_multiplies_food_and_packaging():
    bill = compute_bill([line(45, quantity=3)])
    assert bill.subtotal == 135
    assert bill.packaging == 18  # 6 per plate
    assert bill.gst == 7  # 5% of 135 = 6.75 -> 7
    assert bill.total == bill.subtotal + bill.packaging + bill.delivery + bill.platform + bill.gst


def test_spoken_bill_reads_every_charge():
    bill = compute_bill([line(240)])
    spoken = bill_to_speech(bill, "en")
    for part in ("240", "6", "35", "7", "12", "300"):
        assert part in spoken
    assert "Total 300 rupees" in spoken


def test_spoken_bill_localised():
    bill = compute_bill([line(60)])
    assert "कुल 106 रुपये" in bill_to_speech(bill, "hi")
    assert "ಒಟ್ಟು 106 ರೂಪಾಯಿ" in bill_to_speech(bill, "kn")


def test_offer_discount_is_applied_before_gst_and_spoken():
    offer = Offer(
        code="BIRYANI20", title="20% OFF", discount_type="percent", value=20,
        min_order=299, max_discount=100,
    )
    bill = compute_bill([line(400)], offer)
    assert bill.discount == 80
    assert bill.offer_code == "BIRYANI20"
    assert [entry.key for entry in bill.lines] == [
        "subtotal", "discount", "packaging", "delivery", "platform", "gst",
    ]
    discount_line = next(entry for entry in bill.lines if entry.key == "discount")
    assert discount_line.amount == -80
    assert bill.gst == 16  # 5% of discounted taxable amount (400 - 80)
    assert bill.total == 400 - 80 + 6 + 35 + 12 + 16
    spoken = bill_to_speech(bill, "en")
    assert "discount 80" in spoken and "BIRYANI20" in spoken


def test_offer_below_minimum_gives_no_discount():
    offer = Offer(code="MYSURU40", title="Flat 40", discount_type="flat", value=40, min_order=249, cities=["Mysuru"])
    bill = compute_bill([line(100)], offer)
    assert bill.discount == 0
    assert bill.offer_code is None
    assert "discount" not in [entry.key for entry in bill.lines]

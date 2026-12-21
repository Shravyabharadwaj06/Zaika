"""Order placement and tracking endpoints (touch checkout mirrors voice checkout)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .. import deps
from ..dialogue.session import session_store
from ..providers.base import FoodProviderError
from ..schemas import Address, Cart, Order
from ..services.session_service import build_cart

router = APIRouter(prefix="/api/orders", tags=["orders"])


class PlaceOrderRequest(BaseModel):
    session_id: str
    payment_mode: str | None = None
    address_id: str | None = None


@router.post("", response_model=Order)
def place_order(request: PlaceOrderRequest) -> Order:
    session = session_store.get(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    cart: Cart = build_cart(session, deps.provider)
    if not cart.lines:
        raise HTTPException(status_code=400, detail="Cart is empty")

    mode = (request.payment_mode or session.payment_mode or "").lower()
    if mode not in {"upi", "cod"}:
        raise HTTPException(status_code=400, detail="Choose UPI or cash on delivery before placing the order")

    user = deps.provider.get_user(session.user_id)
    address: Address | None = None
    if user and user.addresses:
        wanted = request.address_id or session.address_id
        address = next((a for a in user.addresses if a.id == wanted), None)
        address = address or next((a for a in user.addresses if a.is_default), user.addresses[0])
    if not address:
        raise HTTPException(status_code=400, detail="No saved delivery address")

    session.payment_mode = mode
    session.address_id = address.id
    session.address_confirmed = True

    try:
        order = deps.provider.place_order(
            session_id=session.id,
            user_id=session.user_id,
            lines=list(session.cart),
            address=address,
            payment_mode=mode,
        )
    except FoodProviderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    session.cart = []
    session.last_order_id = order.id
    session.stage = "placed"
    session.last_question = None
    return order


@router.get("", response_model=list[Order])
def list_orders(session_id: str | None = None) -> list[Order]:
    from ..store import order_store

    if session_id:
        return order_store.list_orders(session_id)
    return []


@router.get("/{order_id}", response_model=Order)
def get_order(order_id: str) -> Order:
    order = deps.provider.track_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.get("/{order_id}/track", response_model=Order)
def track_order(order_id: str) -> Order:
    order = deps.provider.track_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

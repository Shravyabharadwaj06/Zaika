"""Cart endpoints. The cart is per voice session so voice and touch stay in sync."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .. import deps
from ..dialogue.session import session_store
from ..schemas import Cart, CartLine
from ..services.session_service import build_cart

router = APIRouter(prefix="/api/cart", tags=["cart"])


class AddItemRequest(BaseModel):
    item_id: str
    quantity: int = Field(default=1, ge=1, le=20)


class UpdateQuantityRequest(BaseModel):
    quantity: int = Field(ge=0, le=20)


def _session_or_404(session_id: str):
    session = session_store.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


def _add(session, item_id: str, quantity: int) -> Cart:
    item = deps.provider.get_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    restaurant = deps.provider.get_restaurant(item.restaurant_id)
    # single-restaurant cart, same rule as the dialogue manager
    if session.cart and session.cart[0].restaurant_id != item.restaurant_id:
        session.cart = []
    line = next((existing for existing in session.cart if existing.item_id == item_id), None)
    if line:
        line.quantity = min(20, line.quantity + quantity)
    else:
        session.cart.append(
            CartLine(
                item_id=item.id,
                name=item.name,
                restaurant_id=item.restaurant_id,
                restaurant_name=restaurant.name if restaurant else "",
                price=item.price,
                quantity=quantity,
                veg=item.veg,
            )
        )
    return build_cart(session, deps.provider)


@router.get("/{session_id}", response_model=Cart)
def get_cart(session_id: str) -> Cart:
    session = _session_or_404(session_id)
    return build_cart(session, deps.provider)


@router.post("/{session_id}/items", response_model=Cart)
def add_item(session_id: str, request: AddItemRequest) -> Cart:
    session = _session_or_404(session_id)
    return _add(session, request.item_id, request.quantity)


@router.patch("/{session_id}/items/{item_id}", response_model=Cart)
def update_item(session_id: str, item_id: str, request: UpdateQuantityRequest) -> Cart:
    session = _session_or_404(session_id)
    line = next((existing for existing in session.cart if existing.item_id == item_id), None)
    if not line:
        raise HTTPException(status_code=404, detail="Item not in cart")
    if request.quantity == 0:
        session.cart.remove(line)
    else:
        line.quantity = request.quantity
    return build_cart(session, deps.provider)


@router.delete("/{session_id}/items/{item_id}", response_model=Cart)
def remove_item(session_id: str, item_id: str) -> Cart:
    session = _session_or_404(session_id)
    session.cart = [line for line in session.cart if line.item_id != item_id]
    return build_cart(session, deps.provider)


@router.post("/{session_id}/clear", response_model=Cart)
def clear_cart(session_id: str) -> Cart:
    session = _session_or_404(session_id)
    session.cart = []
    return build_cart(session, deps.provider)

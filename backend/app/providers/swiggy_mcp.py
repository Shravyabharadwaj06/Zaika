"""Optional Swiggy MCP food provider.

Swiggy's MCP access needs partner approval. This adapter is a drop-in second
implementation of `FoodProvider`; set `FOOD_PROVIDER=swiggy_mcp` plus
`SWIGGY_MCP_URL` / `SWIGGY_MCP_TOKEN` when access exists. If the MCP endpoint is
missing or fails at startup, the factory falls back to the mock provider, so the
demo never depends on it.
"""

from __future__ import annotations

import httpx

from ..config import Settings
from ..schemas import Address, CartLine, MenuItem, Offer, Order, Restaurant, RestaurantWithMenu, SearchOption, User
from .base import FoodProvider, FoodProviderError


class SwiggyMcpProvider(FoodProvider):
    name = "swiggy_mcp"

    def __init__(self, base_url: str, token: str = "", timeout: float = 8.0) -> None:
        if not base_url:
            raise FoodProviderError("SWIGGY_MCP_URL is not configured")
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout
        self._client: httpx.Client | None = None

    # --------------------------------------------------------------- MCP plumbing
    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _call(self, tool: str, arguments: dict) -> dict:
        """Call one MCP tool over Streamable HTTP (JSON-RPC 2.0)."""
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool, "arguments": arguments},
        }
        try:
            if self._client is None:
                self._client = httpx.Client(timeout=self.timeout)
            response = self._client.post(self.base_url, json=payload, headers=self._headers())
            response.raise_for_status()
            body = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise FoodProviderError(f"Swiggy MCP call '{tool}' failed: {exc}") from exc
        if "error" in body:
            raise FoodProviderError(f"Swiggy MCP error: {body['error']}")
        result = body.get("result") or {}
        if isinstance(result.get("structuredContent"), dict):
            return result["structuredContent"]
        return result

    # ------------------------------------------------------------------ catalogue
    def list_restaurants(self, query=None, cuisine=None, veg_only=False, max_cost_for_two=None, limit=20, city=None) -> list[Restaurant]:
        data = self._call("search_restaurants", {
            "query": query or "", "cuisine": cuisine, "veg_only": veg_only,
            "max_cost_for_two": max_cost_for_two, "limit": limit, "city": city,
        })
        return [Restaurant.model_validate(row) for row in data.get("restaurants", [])]

    def get_restaurant(self, restaurant_id: str) -> Restaurant | None:
        data = self._call("get_restaurant", {"restaurant_id": restaurant_id})
        row = data.get("restaurant")
        return Restaurant.model_validate(row) if row else None

    def get_menu(self, restaurant_id: str) -> list[MenuItem]:
        data = self._call("get_menu", {"restaurant_id": restaurant_id})
        return [MenuItem.model_validate(row) for row in data.get("items", [])]

    def get_menu_with_restaurant(self, restaurant_id: str) -> RestaurantWithMenu | None:
        restaurant = self.get_restaurant(restaurant_id)
        if not restaurant:
            return None
        return RestaurantWithMenu(**restaurant.model_dump(), menu=self.get_menu(restaurant_id))

    def get_item(self, item_id: str) -> MenuItem | None:
        data = self._call("get_item", {"item_id": item_id})
        row = data.get("item")
        return MenuItem.model_validate(row) if row else None

    def search_items(self, query=None, budget=None, diet=None, cuisine=None, restaurant_id=None, limit=5, city=None) -> list[SearchOption]:
        data = self._call("search_items", {
            "query": query or "", "budget": budget, "diet": diet,
            "cuisine": cuisine, "restaurant_id": restaurant_id, "limit": limit, "city": city,
        })
        options: list[SearchOption] = []
        for row in data.get("options", []):
            options.append(SearchOption(
                item=MenuItem.model_validate(row["item"]),
                restaurant=Restaurant.model_validate(row["restaurant"]),
                score=float(row.get("score", 0)),
            ))
        return options

    def get_user(self, user_id: str) -> User | None:
        data = self._call("get_user", {"user_id": user_id})
        row = data.get("user")
        return User.model_validate(row) if row else None

    def quote(self, lines: list[CartLine]) -> dict:
        return self._call("quote", {"items": [line.model_dump() for line in lines]})

    def place_order(self, session_id, user_id, lines, address: Address, payment_mode: str, offer: Offer | None = None) -> Order:
        data = self._call("place_order", {
            "session_id": session_id, "user_id": user_id,
            "items": [line.model_dump() for line in lines],
            "address": address.model_dump(), "payment_mode": payment_mode,
            "offer_code": offer.code if offer else None,
        })
        return Order.model_validate(data["order"])

    def track_order(self, order_id: str) -> Order | None:
        data = self._call("track_order", {"order_id": order_id})
        row = data.get("order")
        return Order.model_validate(row) if row else None

    def health(self) -> dict:
        try:
            self._call("ping", {})
            return {"provider": self.name, "ok": True}
        except FoodProviderError as exc:
            return {"provider": self.name, "ok": False, "error": str(exc)}


def build_swiggy_provider(settings: Settings) -> SwiggyMcpProvider | None:
    if not settings.swiggy_mcp_url:
        return None
    return SwiggyMcpProvider(settings.swiggy_mcp_url, settings.swiggy_mcp_token)

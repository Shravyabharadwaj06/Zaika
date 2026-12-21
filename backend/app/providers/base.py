"""Food-provider interface.

The dialogue manager only ever talks to this interface, so swapping the mock
provider for Swiggy MCP is a one-line configuration change.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from ..schemas import Address, CartLine, MenuItem, Offer, Order, Restaurant, RestaurantWithMenu, SearchOption, User


class FoodProviderError(RuntimeError):
    """Raised when a provider cannot serve a request."""


class FoodProvider(ABC):
    name: str = "base"

    # ------------------------------------------------------------------ catalogue
    @abstractmethod
    def list_restaurants(
        self,
        query: str | None = None,
        cuisine: str | None = None,
        veg_only: bool = False,
        max_cost_for_two: float | None = None,
        limit: int = 20,
        city: str | None = None,
    ) -> list[Restaurant]: ...

    @abstractmethod
    def get_restaurant(self, restaurant_id: str) -> Restaurant | None: ...

    @abstractmethod
    def get_menu(self, restaurant_id: str) -> list[MenuItem]: ...

    @abstractmethod
    def get_menu_with_restaurant(self, restaurant_id: str) -> RestaurantWithMenu | None: ...

    @abstractmethod
    def get_item(self, item_id: str) -> MenuItem | None: ...

    @abstractmethod
    def search_items(
        self,
        query: str | None = None,
        budget: float | None = None,
        diet: str | None = None,
        cuisine: str | None = None,
        restaurant_id: str | None = None,
        limit: int = 5,
        city: str | None = None,
    ) -> list[SearchOption]: ...

    # ----------------------------------------------------------------------- users
    @abstractmethod
    def get_user(self, user_id: str) -> User | None: ...

    def update_user(
        self,
        user_id: str,
        *,
        name: str | None = None,
        phone: str | None = None,
        preferred_language: str | None = None,
    ) -> User:
        raise FoodProviderError("Profile updates are not supported by this provider")

    def add_address(self, user_id: str, address: Address) -> User:
        raise FoodProviderError("Address management is not supported by this provider")

    def update_address(self, user_id: str, address_id: str, updates: dict) -> User:
        raise FoodProviderError("Address management is not supported by this provider")

    def delete_address(self, user_id: str, address_id: str) -> User:
        raise FoodProviderError("Address management is not supported by this provider")

    def list_locations(self) -> list[dict]:
        return []

    # ---------------------------------------------------------------------- orders
    @abstractmethod
    def quote(self, lines: list[CartLine]) -> dict: ...

    @abstractmethod
    def place_order(
        self,
        session_id: str,
        user_id: str,
        lines: list[CartLine],
        address: Address,
        payment_mode: str,
        offer: Offer | None = None,
    ) -> Order: ...

    @abstractmethod
    def track_order(self, order_id: str) -> Order | None: ...

    def health(self) -> dict:
        return {"provider": self.name, "ok": True}

"""Mock food provider, backed by `data/mock/*.json` and the local SQLite store."""

from __future__ import annotations

import json
import re
import uuid
from functools import cached_property
from pathlib import Path

from ..config import get_settings
from ..offers import validate_offer
from ..pricing import compute_bill
from ..schemas import (
    Address,
    CartLine,
    MenuItem,
    Offer,
    Order,
    Restaurant,
    RestaurantWithMenu,
    SearchOption,
    User,
)
from ..store import order_store, profile_store
from .base import FoodProvider, FoodProviderError

# Latin + Devanagari + Kannada aliases mapped to canonical English dish words.
DISH_ALIASES: dict[str, str] = {
    "idly": "idli",
    "idlis": "idli",
    "idlee": "idli",
    "इडली": "idli",
    "इड्ली": "idli",
    "ಇಡ್ಲಿ": "idli",
    "dose": "dosa",
    "dosai": "dosa",
    "dosey": "dosa",
    "डोसा": "dosa",
    "ದೋಸೆ": "dosa",
    "vade": "vada",
    "wada": "vada",
    "वड़ा": "vada",
    "ವಡೆ": "vada",
    "biriyani": "biryani",
    "बिरयानी": "biryani",
    "ಬಿರಿಯಾನಿ": "biryani",
    "thalli": "thali",
    "थाली": "thali",
    "ಥಾಲಿ": "thali",
    "oota": "meals",
    "bhojan": "meals",
    "खाना": "meals",
    "ಊಟ": "meals",
    "anna": "rice",
    "chawal": "rice",
    "अन्न": "rice",
    "ಅನ್ನ": "rice",
    "chai": "coffee",
    "kaapi": "coffee",
    "कॉफ़ी": "coffee",
    "ಕಾಫಿ": "coffee",
    "panipuri": "pani puri",
    "golgappa": "pani puri",
    "पानी पूरी": "pani puri",
    "ಪಾನಿ ಪೂರಿ": "pani puri",
    "momos": "momos",
    "मोमोज": "momos",
    "ಮೊಮೊಸ್": "momos",
    "roti": "roti",
    "रोटी": "roti",
    "ರೊಟ್ಟಿ": "roti",
    "paratha": "paratha",
    "पराठा": "paratha",
    "ಪರೋಟಾ": "paratha",
    "sambar": "sambar",
    "सांभार": "sambar",
    "ಸಾಂಬಾರ್": "sambar",
    "cake": "cake",
    "केक": "cake",
    "ಕೇಕ್": "cake",
    "juice": "juice",
    "जूस": "juice",
    "ಜ್ಯೂಸ್": "juice",
    "shake": "milkshake",
    "शेक": "milkshake",
    "ಶೇಕ್": "milkshake",
    "bath": "bath",
    "बाथ": "bath",
    "ಬಾತ್": "bath",
}

STOPWORDS = {
    "i", "want", "would", "like", "please", "some", "the", "a", "an", "for", "me",
    "order", "get", "need", "give", "show", "find", "under", "within", "below",
    "mujhe", "chahiye", "ek", "do", "karo", "dedo", "de", "do", "lao", "bhejo",
    "beku", "kodi", "swalpa", "ondhu", "maadi", "heli",
    "खाना", "चाहिए", "मुझे", "कृपया", "बेकು", "ಕೊಡಿ", "ಬೇಕು",
}

VEG_WORDS = {"veg", "vegetarian", "veg-only", "शाकाहारी", "ಸಸ್ಯಾಹಾರಿ", "veg only"}
NONVEG_WORDS = {"non-veg", "nonveg", "chicken", "mutton", "fish", "egg", "prawn", "मटन", "चिकन", "ಮಟನ್", "ಚಿಕನ್"}

CUISINE_WORDS = {
    "south indian": "South Indian",
    "udupi": "Udupi",
    "north indian": "North Indian",
    "punjabi": "Punjabi",
    "biryani": "Biryani",
    "chinese": "Chinese",
    "pizza": "Pizza",
    "italian": "Italian",
    "street food": "Street Food",
    "chaat": "Street Food",
    "seafood": "Seafood",
    "coastal": "Coastal",
    "dessert": "Desserts",
    "bakery": "Bakery",
    "beverages": "Beverages",
    "juice": "Juices",
    "meals": "Meals",
    "thali": "North Indian",
    "breakfast": "Breakfast",
    "rolls": "Rolls",
    "मिठाई": "Desserts",
    "चाट": "Street Food",
    "बिरयानी": "Biryani",
}


def _tokens(text: str) -> list[str]:
    raw = re.split(r"[^0-9a-zA-Z\u0900-\u097F\u0C80-\u0CFF]+", text.lower())
    return [tok for tok in raw if tok]


def normalize_query(text: str | None) -> list[str]:
    """Lowercase, expand transliterations and drop filler words."""
    if not text:
        return []
    lowered = text.lower().strip()
    for alias, canonical in DISH_ALIASES.items():
        if alias in lowered:
            lowered = lowered.replace(alias, canonical)
    tokens = [t for t in _tokens(lowered) if t not in STOPWORDS]
    # collapse "pani puri" style pair tokens
    joined = " ".join(tokens)
    merged: list[str] = []
    for token in tokens:
        merged.append(token)
    for phrase in ("pani puri", "masala dosa", "bisi bele bath", "curd rice", "filter coffee"):
        if phrase in joined and phrase not in merged:
            merged.append(phrase)
    return merged


class MockFoodProvider(FoodProvider):
    name = "mock"

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = Path(data_dir or get_settings().data_dir)

    # ------------------------------------------------------------------ load data
    @cached_property
    def restaurants(self) -> list[Restaurant]:
        rows = self._load("restaurants.json")
        return [Restaurant.model_validate(row) for row in rows]

    @cached_property
    def items(self) -> list[MenuItem]:
        rows = self._load("menus.json")
        return [MenuItem.model_validate(row) for row in rows]

    @cached_property
    def users(self) -> list[User]:
        rows = self._load("users.json")
        return [User.model_validate(row) for row in rows]

    def _load(self, filename: str) -> list[dict]:
        path = self.data_dir / filename
        try:
            return json.loads(path.read_text())
        except (OSError, json.JSONDecodeError) as exc:  # pragma: no cover - data is committed
            raise FoodProviderError(f"Could not load {filename}: {exc}") from exc

    @cached_property
    def _restaurant_by_id(self) -> dict[str, Restaurant]:
        return {r.id: r for r in self.restaurants}

    @cached_property
    def _item_by_id(self) -> dict[str, MenuItem]:
        return {i.id: i for i in self.items}

    # ------------------------------------------------------------------ catalogue
    def list_restaurants(
        self,
        query: str | None = None,
        cuisine: str | None = None,
        veg_only: bool = False,
        max_cost_for_two: float | None = None,
        limit: int = 20,
        city: str | None = None,
    ) -> list[Restaurant]:
        tokens = normalize_query(query)
        cuisine_key = (cuisine or "").strip().lower()
        city_key = (city or "").strip().lower()
        results: list[Restaurant] = []
        for restaurant in self.restaurants:
            if city_key and restaurant.city.lower() != city_key:
                continue
            haystack = " ".join(
                [restaurant.name, restaurant.area, *restaurant.cuisines, *restaurant.tags]
            ).lower()
            if tokens and not any(token in haystack for token in tokens):
                continue
            if cuisine_key and not any(cuisine_key in c.lower() for c in restaurant.cuisines):
                continue
            if veg_only and not restaurant.veg_only:
                continue
            if max_cost_for_two and restaurant.cost_for_two > max_cost_for_two:
                continue
            results.append(restaurant)
        results.sort(key=lambda r: (-r.rating, r.delivery_time_min))
        return results[:limit]

    def get_restaurant(self, restaurant_id: str) -> Restaurant | None:
        return self._restaurant_by_id.get(restaurant_id)

    def get_menu(self, restaurant_id: str) -> list[MenuItem]:
        return [item for item in self.items if item.restaurant_id == restaurant_id]

    def get_menu_with_restaurant(self, restaurant_id: str) -> RestaurantWithMenu | None:
        restaurant = self.get_restaurant(restaurant_id)
        if not restaurant:
            return None
        return RestaurantWithMenu(**restaurant.model_dump(), menu=self.get_menu(restaurant_id))

    def get_item(self, item_id: str) -> MenuItem | None:
        return self._item_by_id.get(item_id)

    # --------------------------------------------------------------------- search
    def search_items(
        self,
        query: str | None = None,
        budget: float | None = None,
        diet: str | None = None,
        cuisine: str | None = None,
        restaurant_id: str | None = None,
        limit: int = 5,
        city: str | None = None,
    ) -> list[SearchOption]:
        tokens = normalize_query(query)
        diet = (diet or "").lower()
        cuisine_key = (cuisine or "").strip().lower()
        city_key = (city or "").strip().lower()
        results: list[tuple[float, SearchOption]] = []

        for item in self.items:
            if not item.in_stock:
                continue
            if restaurant_id and item.restaurant_id != restaurant_id:
                continue
            restaurant = self._restaurant_by_id.get(item.restaurant_id)
            if not restaurant:
                continue
            if city_key and restaurant.city.lower() != city_key:
                continue
            if diet == "veg" and not item.veg:
                continue
            if diet == "non-veg" and item.veg:
                continue
            if cuisine_key and not any(cuisine_key in c.lower() for c in restaurant.cuisines):
                continue

            haystack = " ".join(
                [item.name, item.description, item.category, " ".join(item.tags)]
            ).lower()
            score = 0.0
            if tokens:
                hits = [tok for tok in tokens if tok in haystack]
                if not hits:
                    continue
                score += 2.5 * len(hits)
                if any(tok in item.name.lower() for tok in tokens):
                    score += 3.0
                if all(tok in haystack for tok in tokens):
                    score += 1.5
            else:
                score += float(item.tags.count("bestseller"))

            score += (restaurant.rating - 4.0)
            if "bestseller" in item.tags:
                score += 0.5

            line = CartLine(
                item_id=item.id,
                name=item.name,
                restaurant_id=item.restaurant_id,
                restaurant_name=restaurant.name,
                price=item.price,
                quantity=1,
                veg=item.veg,
            )
            if budget:
                projected = compute_bill([line]).total
                if projected > budget:
                    continue
            results.append((score, SearchOption(item=item, restaurant=restaurant, score=round(score, 2))))

        results.sort(key=lambda pair: (-pair[0], pair[1].item.price))
        return [option for _, option in results[:limit]]

    # ----------------------------------------------------------------------- users
    def _seed_user(self, user_id: str) -> User | None:
        for user in self.users:
            if user.id == user_id:
                return user
        return self.users[0] if self.users else None

    def _hydrate_user(self, seed: User) -> User:
        saved = profile_store.get(seed.id)
        if saved:
            try:
                return User.model_validate({**seed.model_dump(mode="json"), **saved})
            except Exception:  # pragma: no cover - corrupt override falls back to seed
                pass
        return seed.model_copy(deep=True)

    def _require_user(self, user_id: str) -> User:
        seed = self._seed_user(user_id)
        if not seed or seed.id != user_id:
            raise FoodProviderError("User not found")
        return self._hydrate_user(seed)

    def _save_user(self, user: User) -> User:
        profile_store.save(user)
        return user.model_copy(deep=True)

    def get_user(self, user_id: str) -> User | None:
        seed = self._seed_user(user_id)
        if not seed:
            return None
        return self._hydrate_user(seed)

    def update_user(
        self,
        user_id: str,
        *,
        name: str | None = None,
        phone: str | None = None,
        preferred_language: str | None = None,
    ) -> User:
        user = self._require_user(user_id)
        updates: dict = {}
        if name is not None:
            updates["name"] = name.strip()
        if phone is not None:
            updates["phone"] = phone.strip()
        if preferred_language is not None:
            updates["preferred_language"] = preferred_language
        if not updates:
            return user
        return self._save_user(user.model_copy(update=updates))

    def add_address(self, user_id: str, address: Address) -> User:
        user = self._require_user(user_id)
        new_address = address.model_copy(deep=True)
        existing_ids = {item.id for item in user.addresses}
        if not new_address.id or new_address.id in existing_ids:
            new_address.id = "addr-" + uuid.uuid4().hex[:6]
        addresses = list(user.addresses)
        if not addresses:
            new_address.is_default = True
        if new_address.is_default:
            addresses = [item.model_copy(update={"is_default": False}) for item in addresses]
        addresses.append(new_address)
        return self._save_user(user.model_copy(update={"addresses": addresses}))

    def update_address(self, user_id: str, address_id: str, updates: dict) -> User:
        user = self._require_user(user_id)
        addresses = [item.model_copy(deep=True) for item in user.addresses]
        target = next((item for item in addresses if item.id == address_id), None)
        if target is None:
            raise FoodProviderError("Address not found")
        allowed = {"label", "line1", "line2", "area", "city", "pincode", "is_default"}
        for key, value in updates.items():
            if key in allowed and value is not None:
                setattr(target, key, value)
        if target.is_default:
            for item in addresses:
                if item.id != target.id:
                    item.is_default = False
        if not any(item.is_default for item in addresses):
            addresses[0].is_default = True
        return self._save_user(user.model_copy(update={"addresses": addresses}))

    def delete_address(self, user_id: str, address_id: str) -> User:
        user = self._require_user(user_id)
        addresses = [item.model_copy(deep=True) for item in user.addresses]
        target = next((item for item in addresses if item.id == address_id), None)
        if target is None:
            raise FoodProviderError("Address not found")
        if len(addresses) <= 1:
            raise FoodProviderError("Keep at least one saved delivery address.")
        was_default = target.is_default
        addresses = [item for item in addresses if item.id != address_id]
        if was_default or not any(item.is_default for item in addresses):
            addresses[0].is_default = True
        return self._save_user(user.model_copy(update={"addresses": addresses}))

    def list_locations(self) -> list[dict]:
        path = self.data_dir / "locations.json"
        try:
            data = json.loads(path.read_text())
        except (OSError, json.JSONDecodeError):
            return []
        counts: dict[str, int] = {}
        for restaurant in self.restaurants:
            counts[restaurant.city] = counts.get(restaurant.city, 0) + 1
        cities = []
        for city in data.get("cities", []):
            name = city.get("name", "")
            if not name:
                continue
            cities.append({**city, "restaurant_count": counts.get(name, 0)})
        return cities

    # ---------------------------------------------------------------------- orders
    def quote(self, lines: list[CartLine], offer: Offer | None = None) -> dict:
        return compute_bill(lines, offer).model_dump()

    def place_order(
        self,
        session_id: str,
        user_id: str,
        lines: list[CartLine],
        address: Address,
        payment_mode: str,
        offer: Offer | None = None,
    ) -> Order:
        if not lines:
            raise FoodProviderError("Cannot place an order with an empty cart")
        if payment_mode not in {"upi", "cod"}:
            raise FoodProviderError(f"Unsupported payment mode: {payment_mode}")
        restaurant_id = lines[0].restaurant_id
        if any(line.restaurant_id != restaurant_id for line in lines):
            raise FoodProviderError("All items must be from a single restaurant for this demo")
        restaurant = self.get_restaurant(restaurant_id)
        if not restaurant:
            raise FoodProviderError(f"Unknown restaurant {restaurant_id}")
        if offer is not None:
            error = validate_offer(offer, lines, restaurant)
            if error:
                raise FoodProviderError(error)
        bill = compute_bill(lines, offer)
        return order_store.create_order(
            session_id=session_id,
            user_id=user_id,
            restaurant_id=restaurant_id,
            restaurant_name=restaurant.name,
            lines=lines,
            bill=bill,
            address=address,
            payment_mode=payment_mode,
            eta_minutes=restaurant.delivery_time_min,
        )

    def track_order(self, order_id: str) -> Order | None:
        return order_store.get_order(order_id)

    def health(self) -> dict:
        return {
            "provider": self.name,
            "ok": True,
            "restaurants": len(self.restaurants),
            "menu_items": len(self.items),
        }

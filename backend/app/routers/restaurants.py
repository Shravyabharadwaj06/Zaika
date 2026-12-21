"""Restaurant, menu and item-search endpoints used by the Swiggy-style UI."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from .. import deps
from ..schemas import MenuItem, Restaurant, RestaurantWithMenu, SearchOption

router = APIRouter(prefix="/api", tags=["food"])


@router.get("/restaurants", response_model=list[Restaurant])
def list_restaurants(
    q: str | None = Query(default=None),
    cuisine: str | None = Query(default=None),
    veg: bool = Query(default=False),
    max_cost: float | None = Query(default=None, gt=0),
    limit: int = Query(default=50, ge=1, le=100),
    city: str | None = Query(default=None),
) -> list[Restaurant]:
    return deps.provider.list_restaurants(
        query=q, cuisine=cuisine, veg_only=veg, max_cost_for_two=max_cost, limit=limit, city=city
    )


@router.get("/categories")
def list_categories(city: str | None = Query(default=None)) -> dict:
    restaurants = deps.provider.list_restaurants(limit=100, city=city)
    cuisines: dict[str, int] = {}
    for restaurant in restaurants:
        for cuisine in restaurant.cuisines:
            cuisines[cuisine] = cuisines.get(cuisine, 0) + 1
    ordered = sorted(cuisines.items(), key=lambda pair: (-pair[1], pair[0]))
    return {"categories": [{"name": name, "count": count} for name, count in ordered]}


@router.get("/restaurants/{restaurant_id}", response_model=RestaurantWithMenu)
def get_restaurant(restaurant_id: str) -> RestaurantWithMenu:
    restaurant = deps.provider.get_menu_with_restaurant(restaurant_id)
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    return restaurant


@router.get("/restaurants/{restaurant_id}/menu", response_model=list[MenuItem])
def get_menu(restaurant_id: str) -> list[MenuItem]:
    if not deps.provider.get_restaurant(restaurant_id):
        raise HTTPException(status_code=404, detail="Restaurant not found")
    return deps.provider.get_menu(restaurant_id)


@router.get("/search/items", response_model=list[SearchOption])
def search_items(
    q: str | None = Query(default=None),
    budget: float | None = Query(default=None, gt=0),
    diet: str | None = Query(default=None),
    cuisine: str | None = Query(default=None),
    restaurant_id: str | None = Query(default=None),
    limit: int = Query(default=8, ge=1, le=30),
    city: str | None = Query(default=None),
) -> list[SearchOption]:
    return deps.provider.search_items(
        query=q, budget=budget, diet=diet, cuisine=cuisine, restaurant_id=restaurant_id, limit=limit,
        city=city,
    )

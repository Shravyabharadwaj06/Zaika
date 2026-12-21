"""Profile, saved-address, serviceable-location and session-location endpoints."""

from __future__ import annotations

import re

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .. import deps
from ..dialogue.session import session_store
from ..providers.base import FoodProviderError
from ..schemas import Address, Language, User
from ..services.session_service import build_cart, location_payload

router = APIRouter(prefix="/api", tags=["profile"])


class ProfileUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=80)
    phone: str | None = Field(default=None, max_length=24)
    preferred_language: Language | None = None


class AddressCreate(BaseModel):
    label: str = Field(default="Home", max_length=30)
    line1: str = Field(min_length=1, max_length=140)
    line2: str = Field(default="", max_length=140)
    area: str = Field(min_length=1, max_length=80)
    city: str = Field(min_length=1, max_length=60)
    pincode: str = Field(min_length=6, max_length=6)
    is_default: bool = False


class AddressUpdate(BaseModel):
    label: str | None = Field(default=None, max_length=30)
    line1: str | None = Field(default=None, max_length=140)
    line2: str | None = Field(default=None, max_length=140)
    area: str | None = Field(default=None, max_length=80)
    city: str | None = Field(default=None, max_length=60)
    pincode: str | None = Field(default=None, min_length=6, max_length=6)
    is_default: bool | None = None


class LocationUpdate(BaseModel):
    address_id: str | None = None
    city: str | None = None
    area: str | None = None


def _serviceable_cities() -> dict[str, dict]:
    return {str(city.get("name", "")).lower(): city for city in deps.provider.list_locations()}


def _canonical_city(raw: str) -> dict:
    city = _serviceable_cities().get(raw.strip().lower())
    if city is None:
        raise HTTPException(status_code=400, detail=f"We do not deliver in {raw.strip()} yet.")
    return city


def _clean_phone(raw: str) -> str:
    cleaned = re.sub(r"[\s-]+", "", raw.strip())
    if not re.fullmatch(r"\+?[0-9]{10,13}", cleaned):
        raise HTTPException(status_code=400, detail="Enter a valid phone number with 10 to 13 digits.")
    return cleaned


def _clean_pincode(raw: str) -> str:
    cleaned = raw.strip()
    if not re.fullmatch(r"[0-9]{6}", cleaned):
        raise HTTPException(status_code=400, detail="Enter a valid 6-digit pincode.")
    return cleaned


def _clean_address_fields(data: dict) -> dict:
    cleaned = dict(data)
    if "label" in cleaned:
        cleaned["label"] = (cleaned["label"] or "").strip() or "Home"
    if "line1" in cleaned:
        cleaned["line1"] = (cleaned["line1"] or "").strip()
        if len(cleaned["line1"]) < 3:
            raise HTTPException(status_code=400, detail="Enter a valid flat, house or building address.")
    if "line2" in cleaned:
        cleaned["line2"] = (cleaned["line2"] or "").strip()
    if "area" in cleaned:
        cleaned["area"] = (cleaned["area"] or "").strip()
        if not cleaned["area"]:
            raise HTTPException(status_code=400, detail="Choose or enter a locality.")
    if "city" in cleaned:
        cleaned["city"] = _canonical_city(cleaned["city"] or "")["name"]
    if "pincode" in cleaned:
        cleaned["pincode"] = _clean_pincode(cleaned["pincode"] or "")
    return cleaned


def _user_or_404(user_id: str) -> User:
    user = deps.provider.get_user(user_id)
    if not user or user.id != user_id:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/locations")
def list_locations() -> dict:
    return {"cities": deps.provider.list_locations()}


@router.get("/users/{user_id}", response_model=User)
def get_user(user_id: str) -> User:
    return _user_or_404(user_id)


@router.patch("/users/{user_id}", response_model=User)
def update_profile(user_id: str, request: ProfileUpdate) -> User:
    _user_or_404(user_id)
    updates: dict = {}
    if request.name is not None:
        name = " ".join(request.name.split())
        if len(name) < 2 or len(name) > 60:
            raise HTTPException(status_code=400, detail="Name must be between 2 and 60 characters.")
        updates["name"] = name
    if request.phone is not None:
        updates["phone"] = _clean_phone(request.phone)
    if request.preferred_language is not None:
        updates["preferred_language"] = request.preferred_language
    if not updates:
        raise HTTPException(status_code=400, detail="Nothing to update.")
    try:
        return deps.provider.update_user(user_id, **updates)
    except FoodProviderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/users/{user_id}/addresses", response_model=User)
def add_address(user_id: str, request: AddressCreate) -> User:
    _user_or_404(user_id)
    cleaned = _clean_address_fields(request.model_dump())
    try:
        return deps.provider.add_address(
            user_id,
            Address(
                id="",
                label=cleaned["label"],
                line1=cleaned["line1"],
                line2=cleaned["line2"],
                area=cleaned["area"],
                city=cleaned["city"],
                pincode=cleaned["pincode"],
                is_default=bool(cleaned.get("is_default")),
            ),
        )
    except FoodProviderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/users/{user_id}/addresses/{address_id}", response_model=User)
def update_address(user_id: str, address_id: str, request: AddressUpdate) -> User:
    _user_or_404(user_id)
    raw = request.model_dump(exclude_none=True)
    cleaned = _clean_address_fields(raw) if raw else {}
    if not cleaned:
        raise HTTPException(status_code=400, detail="Nothing to update.")
    try:
        return deps.provider.update_address(user_id, address_id, cleaned)
    except FoodProviderError as exc:
        status = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc


@router.delete("/users/{user_id}/addresses/{address_id}", response_model=User)
def delete_address(user_id: str, address_id: str) -> User:
    _user_or_404(user_id)
    try:
        return deps.provider.delete_address(user_id, address_id)
    except FoodProviderError as exc:
        status = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc


@router.patch("/session/{session_id}/location")
def update_session_location(session_id: str, request: LocationUpdate) -> dict:
    session = session_store.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    user = deps.provider.get_user(session.user_id)

    if request.address_id:
        if not user:
            raise HTTPException(status_code=400, detail="No saved delivery addresses found.")
        address = next((item for item in user.addresses if item.id == request.address_id), None)
        if address is None:
            raise HTTPException(status_code=404, detail="Selected address was not found.")
        session.address_id = address.id
        session.city = address.city
        session.area = address.area
        session.address_confirmed = False
    else:
        if not request.city and not request.area:
            raise HTTPException(status_code=400, detail="Choose a city or area to explore.")
        city_row = _canonical_city(request.city or session.city or "Bengaluru")
        city_name = city_row["name"]
        canonical_areas = {
            str(entry.get("name", "")).lower(): str(entry.get("name", ""))
            for entry in city_row.get("areas", [])
        }
        requested_area = (request.area or "").strip()
        if requested_area:
            area = canonical_areas.get(requested_area.lower())
            if not area:
                raise HTTPException(
                    status_code=400,
                    detail=f"{requested_area} is not a serviceable area in {city_name}. Pick an area from the list.",
                )
        elif session.city and session.city.lower() == city_name.lower() and session.area:
            area = session.area
        else:
            area = next(iter(canonical_areas.values()), "")
        session.city = city_name
        session.area = area
        session.address_id = None
        session.address_confirmed = False

    cart = build_cart(session, deps.provider)
    restaurant_count = sum(
        1
        for restaurant in deps.provider.list_restaurants(limit=100, city=session.city)
    )
    return {
        "location": location_payload(session, user),
        "user": user.model_dump(mode="json") if user else None,
        "cart": cart.model_dump(mode="json"),
        "restaurant_count": restaurant_count,
    }

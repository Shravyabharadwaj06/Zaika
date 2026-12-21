"""Pick the active food provider, falling back to mock when MCP is unavailable."""

from __future__ import annotations

import logging

from ..config import get_settings
from .base import FoodProvider, FoodProviderError
from .mock_provider import MockFoodProvider
from .swiggy_mcp import build_swiggy_provider

logger = logging.getLogger(__name__)


def get_provider() -> FoodProvider:
    settings = get_settings()
    if settings.food_provider == "swiggy_mcp":
        try:
            provider = build_swiggy_provider(settings)
            if provider is None:
                raise FoodProviderError("SWIGGY_MCP_URL is not set")
            logger.info("Using Swiggy MCP food provider")
            return provider
        except FoodProviderError as exc:
            logger.warning("Swiggy MCP unavailable (%s); falling back to mock provider", exc)
    return MockFoodProvider(settings.data_dir)

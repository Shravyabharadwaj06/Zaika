"""Shared singletons (provider + dialogue manager) used by API routes."""

from __future__ import annotations

from .dialogue.manager import DialogueManager
from .providers.base import FoodProvider
from .providers.factory import get_provider

provider: FoodProvider = get_provider()
manager = DialogueManager(provider)

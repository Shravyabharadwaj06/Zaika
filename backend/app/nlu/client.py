"""NLU client: call the NLU service's `/predict` first, with the rule-based stub as fallback."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass

import httpx

from ..config import get_settings
from ..schemas import PredictRequest, PredictResponse
from . import rule_based

logger = logging.getLogger(__name__)


@dataclass
class NluHealth:
    model_url: str
    reachable: bool
    model_version: str = ""
    force_stub: bool = False
    last_error: str = ""


class NluClient:
    def __init__(self) -> None:
        self._settings = get_settings()
        self._last_error = ""

    @property
    def url(self) -> str:
        return self._settings.nlu_url

    def predict(self, request: PredictRequest) -> PredictResponse:
        if self._settings.nlu_force_stub:
            response = rule_based.predict(request)
            response.source = "stub"
            return response
        try:
            started = time.perf_counter()
            with httpx.Client(timeout=self._settings.nlu_timeout_seconds) as client:
                raw = client.post(f"{self.url}/predict", json=request.model_dump())
                raw.raise_for_status()
                payload = raw.json()
            elapsed = (time.perf_counter() - started) * 1000
            logger.info("NLU /predict ok in %.0f ms", elapsed)
            response = PredictResponse.model_validate({**payload, "source": "model"})
            self._last_error = ""
            return response
        except (httpx.HTTPError, ValueError, TypeError) as exc:
            self._last_error = f"{type(exc).__name__}: {exc}"
            logger.warning("NLU model unavailable (%s); using rule-based stub", self._last_error)
            response = rule_based.predict(request)
            response.source = "stub_fallback"
            return response

    def health(self) -> NluHealth:
        if self._settings.nlu_force_stub:
            return NluHealth(model_url=self.url, reachable=False, force_stub=True, last_error="forced stub")
        try:
            with httpx.Client(timeout=2.0) as client:
                raw = client.get(f"{self.url}/health")
                raw.raise_for_status()
                body = raw.json()
            return NluHealth(
                model_url=self.url,
                reachable=True,
                model_version=str(body.get("model_version", "")),
            )
        except (httpx.HTTPError, ValueError) as exc:
            return NluHealth(model_url=self.url, reachable=False, last_error=str(exc))


nlu_client = NluClient()

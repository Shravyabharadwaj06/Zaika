"""Speech-to-text adapters (Sarvam, Bhashini) with a graceful "type instead" path.

The browser records audio with MediaRecorder and posts it to the backend. If no
ASR provider is configured or the provider returns nothing, the API answers with
`needs_text_input=True` so the UI can ask the user to repeat or type.
"""

from __future__ import annotations

import base64
import logging
from dataclasses import dataclass

import httpx

from ..config import get_settings

logger = logging.getLogger(__name__)

LANGUAGE_CODES = {"en": "en-IN", "hi": "hi-IN", "kn": "kn-IN", "ta": "ta-IN", "te": "te-IN", "mixed": "en-IN"}


@dataclass
class AsrResult:
    text: str = ""
    provider: str = "none"
    error: str = ""

    @property
    def ok(self) -> bool:
        return bool(self.text.strip())


class AsrUnavailable(RuntimeError):
    pass


def _sarvam_configured() -> bool:
    return bool(get_settings().sarvam_api_key.strip())


def _bhashini_configured() -> bool:
    return bool(get_settings().bhashini_api_key.strip())


def active_asr_provider() -> str:
    settings = get_settings()
    if settings.asr_provider in {"sarvam", "bhashini"}:
        return settings.asr_provider
    if _sarvam_configured():
        return "sarvam"
    if _bhashini_configured():
        return "bhashini"
    return "none"


def transcribe(audio: bytes, language: str = "en", mime: str = "audio/webm") -> AsrResult:
    provider = active_asr_provider()
    if not audio:
        return AsrResult(provider=provider, error="empty audio")
    if provider == "sarvam":
        return _sarvam_transcribe(audio, language, mime)
    if provider == "bhashini":
        return _bhashini_transcribe(audio, language)
    return AsrResult(provider="none", error="no ASR provider configured")


def _sarvam_transcribe(audio: bytes, language: str, mime: str) -> AsrResult:
    settings = get_settings()
    extension = "wav" if "wav" in mime else "webm"
    files = {"file": (f"audio.{extension}", audio, mime)}
    data = {
        "model": "saarika:v2",
        "language_code": LANGUAGE_CODES.get(language, "en-IN"),
    }
    headers = {"api-subscription-key": settings.sarvam_api_key}
    try:
        with httpx.Client(timeout=20.0) as client:
            response = client.post(
                f"{settings.sarvam_base_url}/speech-to-text",
                headers=headers,
                files=files,
                data=data,
            )
            response.raise_for_status()
            body = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Sarvam ASR failed: %s", exc)
        return AsrResult(provider="sarvam", error=str(exc))
    text = (body.get("transcript") or "").strip()
    if not text:
        return AsrResult(provider="sarvam", error="empty transcript")
    return AsrResult(text=text, provider="sarvam")


def _bhashini_transcribe(audio: bytes, language: str) -> AsrResult:
    """Bhashini ULCA pipeline (ASR). Requires an approved pipeline config."""
    settings = get_settings()
    payload = {
        "pipelineTasks": [
            {
                "taskType": "asr",
                "config": {
                    "language": {"sourceLanguage": language if language != "mixed" else "en"},
                    "audioFormat": "wav",
                    "samplingRate": 16000,
                },
            }
        ],
        "inputData": {"audio": [{"audioContent": base64.b64encode(audio).decode("ascii")}]},
    }
    headers = {"Authorization": settings.bhashini_api_key, "Content-Type": "application/json"}
    try:
        with httpx.Client(timeout=20.0) as client:
            response = client.post(
                f"{settings.bhashini_base_url}/services/inference/pipeline", json=payload, headers=headers
            )
            response.raise_for_status()
            body = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Bhashini ASR failed: %s", exc)
        return AsrResult(provider="bhashini", error=str(exc))
    try:
        text = body["pipelineResponse"][0]["output"][0]["source"]
    except (KeyError, IndexError, TypeError):
        return AsrResult(provider="bhashini", error="unexpected Bhashini response")
    return AsrResult(text=(text or "").strip(), provider="bhashini")


def asr_status() -> dict:
    provider = active_asr_provider()
    return {"provider": provider, "configured": provider != "none", "browser_fallback": True}

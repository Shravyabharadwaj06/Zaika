"""Text-to-speech adapters (Sarvam, Bhashini).

When no TTS provider is configured the backend returns `provider="browser"` and
the frontend speaks with `speechSynthesis`, so the demo always has a voice.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import httpx

from ..config import get_settings

logger = logging.getLogger(__name__)

TARGET_CODES = {"en": "en-IN", "hi": "hi-IN", "kn": "kn-IN", "ta": "ta-IN", "te": "te-IN", "mixed": "hi-IN"}
SARVAM_SPEAKERS = {"en": "anushka", "hi": "anushka", "kn": "anushka", "ta": "anushka", "te": "anushka"}


@dataclass
class TtsResult:
    audio_base64: str | None = None
    mime: str = "audio/wav"
    provider: str = "browser"
    error: str = ""

    @property
    def has_audio(self) -> bool:
        return bool(self.audio_base64)


def active_tts_provider() -> str:
    settings = get_settings()
    if settings.tts_provider in {"sarvam", "bhashini"}:
        return settings.tts_provider
    if settings.sarvam_api_key.strip():
        return "sarvam"
    if settings.bhashini_api_key.strip():
        return "bhashini"
    return "browser"


def synthesize(text: str, language: str = "en") -> TtsResult:
    provider = active_tts_provider()
    clean = (text or "").strip()
    if not clean:
        return TtsResult(provider=provider, error="empty text")
    if provider == "sarvam":
        return _sarvam_tts(clean, language)
    if provider == "bhashini":
        return _bhashini_tts(clean, language)
    return TtsResult(provider="browser")


def _sarvam_tts(text: str, language: str) -> TtsResult:
    """Short replies only: Sarvam limits payloads, and short audio is faster."""
    settings = get_settings()
    payload = {
        "text": text[:480],
        "target_language_code": TARGET_CODES.get(language, "en-IN"),
        "speaker": SARVAM_SPEAKERS.get(language, "anushka"),
        "model": "bulbul:v2",
        "pace": 1.0,
        "speech_sample_rate": 22050,
    }
    headers = {"api-subscription-key": settings.sarvam_api_key, "Content-Type": "application/json"}
    try:
        with httpx.Client(timeout=20.0) as client:
            response = client.post(f"{settings.sarvam_base_url}/text-to-speech", json=payload, headers=headers)
            response.raise_for_status()
            body = response.json()
        audio = (body.get("audios") or [""])[0]
        if not audio:
            return TtsResult(provider="browser", error="sarvam returned no audio")
        return TtsResult(audio_base64=audio, mime="audio/wav", provider="sarvam")
    except (httpx.HTTPError, ValueError, IndexError) as exc:
        logger.warning("Sarvam TTS failed: %s", exc)
        return TtsResult(provider="browser", error=str(exc))


def _bhashini_tts(text: str, language: str) -> TtsResult:
    settings = get_settings()
    payload = {
        "pipelineTasks": [
            {
                "taskType": "tts",
                "config": {
                    "language": {"sourceLanguage": language if language != "mixed" else "hi"},
                    "gender": "female",
                    "speed": 1.0,
                },
            }
        ],
        "inputData": {"input": [{"source": text[:480]}]},
    }
    headers = {"Authorization": settings.bhashini_api_key, "Content-Type": "application/json"}
    try:
        with httpx.Client(timeout=20.0) as client:
            response = client.post(
                f"{settings.bhashini_base_url}/services/inference/pipeline", json=payload, headers=headers
            )
            response.raise_for_status()
            body = response.json()
        audio = body["pipelineResponse"][0]["audio"][0]["audioContent"]
        return TtsResult(audio_base64=audio, mime="audio/wav", provider="bhashini")
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
        logger.warning("Bhashini TTS failed: %s", exc)
        return TtsResult(provider="browser", error=str(exc))


def tts_status() -> dict:
    provider = active_tts_provider()
    return {"provider": provider, "configured": provider != "browser", "browser_fallback": True}

"""Zaika backend application entrypoint."""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import deps
from .config import get_settings
from .nlu.client import nlu_client
from .routers import cart, offers, orders, profile, restaurants, session, voice, ws
from .voice import asr, tts

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="Voice-first food ordering backend: ASR, NLU client, dialogue manager, food provider, TTS.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(session.router)
app.include_router(voice.router)
app.include_router(restaurants.router)
app.include_router(profile.router)
app.include_router(offers.router)
app.include_router(cart.router)
app.include_router(orders.router)
app.include_router(ws.router)


@app.get("/")
def root() -> dict:
    return {"name": settings.app_name, "docs": "/docs", "health": "/api/health"}


@app.get("/api/health")
def health() -> dict:
    nlu = nlu_client.health()
    provider = deps.provider.health()
    return {
        "status": "ok",
        "food_provider": provider,
        "nlu": {
            "url": nlu.model_url,
            "reachable": nlu.reachable,
            "model_version": nlu.model_version,
            "force_stub": nlu.force_stub,
            "last_error": nlu.last_error,
            "stub_available": True,
        },
        "asr": asr.asr_status(),
        "tts": tts.tts_status(),
        "fallbacks": {
            "low_confidence": "clarifying question",
            "model_down": "rule-based stub",
            "asr_empty": "repeat + text input",
            "mcp_unavailable": "mock provider",
            "payment": "explicit confirmation required",
        },
    }


def main() -> None:  # pragma: no cover - manual runner
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=False)


if __name__ == "__main__":  # pragma: no cover
    main()

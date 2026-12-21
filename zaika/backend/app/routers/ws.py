"""WebSocket channel for live voice sessions: browser <-> backend dialogue loop."""

from __future__ import annotations

import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from starlette.concurrency import run_in_threadpool

from .. import deps
from ..config import get_settings
from ..i18n import normalize_language
from ..schemas import TurnRequest
from ..services.voice_service import run_turn
from ..dialogue.session import session_store

logger = logging.getLogger(__name__)
router = APIRouter(tags=["voice"])


async def _send(websocket: WebSocket, payload: dict) -> None:
    await websocket.send_text(json.dumps(payload, default=str))


@router.websocket("/ws")
async def voice_socket(websocket: WebSocket) -> None:
    await websocket.accept()
    settings = get_settings()
    session_id = websocket.query_params.get("session_id")
    language = normalize_language(websocket.query_params.get("language") or settings.default_language)

    session = session_store.get(session_id) if session_id else None
    if session is None:
        session = session_store.create(settings.demo_user_id, language)
    else:
        session.language = language

    await _send(
        websocket,
        {"type": "session", "session_id": session.id, "language": session.language},
    )

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                message = json.loads(raw)
            except json.JSONDecodeError:
                await _send(websocket, {"type": "error", "message": "invalid JSON"})
                continue

            kind = message.get("type", "turn")

            if kind == "ping":
                await _send(websocket, {"type": "pong"})
                continue

            if kind == "language":
                session.language = normalize_language(message.get("language"))
                await _send(websocket, {"type": "language", "language": session.language})
                continue

            if kind != "turn":
                await _send(websocket, {"type": "error", "message": f"unknown message type {kind}"})
                continue

            await _send(websocket, {"type": "listening"})
            payload = TurnRequest(
                session_id=session.id,
                text=message.get("text"),
                audio_base64=message.get("audio_base64"),
                audio_mime=message.get("audio_mime") or "audio/webm",
                language=normalize_language(message.get("language") or session.language),
            )
            try:
                result = await run_in_threadpool(run_turn, payload, deps.provider, deps.manager)
            except Exception as exc:  # noqa: BLE001 - keep the socket alive on unexpected errors
                logger.exception("voice turn failed over websocket")
                await _send(websocket, {"type": "error", "message": str(exc)})
                continue
            await _send(websocket, {"type": "turn_result", **result.model_dump(mode="json")})
    except WebSocketDisconnect:
        logger.info("websocket disconnected for session %s", session.id)

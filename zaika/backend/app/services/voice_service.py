"""One voice turn: ASR -> NLU -> dialogue -> TTS -> response payload."""

from __future__ import annotations

import base64
import logging
import time

from ..config import get_settings
from ..dialogue.manager import DialogueManager, TurnResult
from ..i18n import normalize_language, t
from ..nlu.client import nlu_client
from ..providers.base import FoodProvider
from ..schemas import (
    ConversationState,
    PredictRequest,
    Slots,
    TurnRequest,
    TurnResponse,
    UIEvent,
)
from ..voice import asr, tts
from .session_service import build_cart, resolve_session

logger = logging.getLogger(__name__)


def _state_payload(session, provider: FoodProvider) -> ConversationState:
    cart = build_cart(session, provider)
    return ConversationState(
        current_dish=session.query.get("dish"),
        budget=session.query.get("budget"),
        cart=[
            {"item_id": line.item_id, "name": line.name, "quantity": line.quantity, "price": line.price}
            for line in cart.lines
        ],
        last_question=session.last_question,
    )


def _empty_transcript_response(session, language: str, started: float, provider: FoodProvider) -> TurnResponse:
    cart = build_cart(session, provider)
    reply = t("asr_empty", language)
    audio = tts.synthesize(reply, language)
    return TurnResponse(
        session_id=session.id,
        transcript="",
        reply=reply,
        language=normalize_language(language),
        intent="unknown",
        confidence=0,
        stage=session.stage,
        cart=cart,
        bill=cart.bill,
        needs_text_input=True,
        events=[UIEvent(type="input_mode", payload={"mode": "text"})],
        audio_base64=audio.audio_base64,
        audio_mime=audio.mime if audio.has_audio else None,
        latency_ms=int((time.perf_counter() - started) * 1000),
    )


def run_turn(payload: TurnRequest, provider: FoodProvider, manager: DialogueManager) -> TurnResponse:
    started = time.perf_counter()
    settings = get_settings()
    session = resolve_session(payload, provider)

    if payload.language:
        session.language = normalize_language(payload.language)
    language = normalize_language(session.language)

    transcript = (payload.text or "").strip()

    # ---------------------------------------------------------------- speech to text
    if not transcript and payload.audio_base64:
        try:
            audio_bytes = base64.b64decode(payload.audio_base64)
        except (ValueError, TypeError):
            logger.warning("Invalid base64 audio payload")
            return _empty_transcript_response(session, language, started, provider)
        try:
            result = asr.transcribe(audio_bytes, language, payload.audio_mime)
        except Exception as exc:  # noqa: BLE001 - ASR is an external dependency
            logger.warning("ASR raised: %s", exc)
            result = asr.AsrResult(provider=asr.active_asr_provider(), error=str(exc))
        transcript = result.text

    if not transcript:
        return _empty_transcript_response(session, language, started, provider)

    session.remember("user", transcript)

    # ---------------------------------------------------------------- model or stub
    predict_request = PredictRequest(
        text=transcript,
        language_hint=language,  # type: ignore[arg-type]
        state=_state_payload(session, provider),
    )
    nlu = nlu_client.predict(predict_request)

    # ------------------------------------------------------------------- dialogue
    result: TurnResult = manager.handle(session, nlu, transcript)
    language = normalize_language(result.language)
    session.remember("assistant", result.reply)

    speech = tts.synthesize(result.reply, language) if result.reply else tts.TtsResult(provider="browser")

    return TurnResponse(
        session_id=session.id,
        transcript=transcript,
        reply=result.reply,
        language=language,  # type: ignore[arg-type]
        intent=result.intent,  # type: ignore[arg-type]
        confidence=result.confidence,
        slots=result.nlu_slots if isinstance(result.nlu_slots, Slots) else Slots(),
        nlu_source=result.nlu_source,
        stage=result.stage,
        ask=result.ask,
        options=result.options,
        cart=result.cart or build_cart(session, provider),
        bill=result.bill or (result.cart.bill if result.cart else build_cart(session, provider).bill),
        order=result.order,
        events=result.events,
        needs_text_input=result.needs_text_input,
        audio_base64=speech.audio_base64,
        audio_mime=speech.mime if speech.has_audio else None,
        latency_ms=int((time.perf_counter() - started) * 1000),
    )

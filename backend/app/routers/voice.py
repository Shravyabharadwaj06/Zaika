"""POST /api/voice/turn - one typed or spoken turn through the full pipeline."""

from __future__ import annotations

from fastapi import APIRouter

from .. import deps
from ..schemas import TurnRequest, TurnResponse
from ..services.voice_service import run_turn

router = APIRouter(prefix="/api/voice", tags=["voice"])


@router.post("/turn", response_model=TurnResponse)
def voice_turn(payload: TurnRequest) -> TurnResponse:
    return run_turn(payload, deps.provider, deps.manager)

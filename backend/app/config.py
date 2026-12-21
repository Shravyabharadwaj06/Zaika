"""Runtime configuration for the Zaika backend.

Every value can be overridden with an environment variable; see `.env.example`.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
DATA_DIR = REPO_ROOT / "data" / "mock"


def _bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError:
        return default


def _origins() -> tuple[str, ...]:
    raw = os.getenv("CORS_ORIGINS", "")
    defaults = ("http://localhost:5173", "http://127.0.0.1:5173")
    parsed = tuple(o.strip() for o in raw.split(",") if o.strip())
    return parsed or defaults


@dataclass(frozen=True)
class Settings:
    # --- core ---
    app_name: str = "Zaika Backend"
    cors_origins: tuple[str, ...] = ()
    data_dir: Path = DATA_DIR
    database_url: str = ""
    demo_user_id: str = ""
    default_language: str = ""

    # --- food provider ---
    food_provider: str = ""
    swiggy_mcp_url: str = ""
    swiggy_mcp_token: str = ""

    # --- NLU (Person B's model service) ---
    nlu_url: str = ""
    nlu_timeout_seconds: float = 0
    nlu_min_confidence: float = 0
    nlu_force_stub: bool = False

    # --- voice ---
    asr_provider: str = ""
    tts_provider: str = ""
    sarvam_api_key: str = ""
    sarvam_base_url: str = ""
    bhashini_api_key: str = ""
    bhashini_base_url: str = ""

    # --- demo behaviour ---
    tracking_stage_seconds: int = 0


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(
        cors_origins=_origins(),
        data_dir=Path(os.getenv("DATA_DIR", str(DATA_DIR))),
        database_url=os.getenv("DATABASE_URL", "sqlite:///./zaika.db"),
        demo_user_id=os.getenv("DEMO_USER_ID", "user-demo-1"),
        default_language=os.getenv("DEFAULT_LANGUAGE", "en"),
        food_provider=os.getenv("FOOD_PROVIDER", "mock"),
        swiggy_mcp_url=os.getenv("SWIGGY_MCP_URL", ""),
        swiggy_mcp_token=os.getenv("SWIGGY_MCP_TOKEN", ""),
        nlu_url=os.getenv("NLU_URL", "http://localhost:8001").rstrip("/"),
        nlu_timeout_seconds=_float("NLU_TIMEOUT_SECONDS", 6.0),
        nlu_min_confidence=_float("NLU_MIN_CONFIDENCE", 0.55),
        nlu_force_stub=_bool("NLU_FORCE_STUB", False),
        asr_provider=os.getenv("ASR_PROVIDER", "auto"),
        tts_provider=os.getenv("TTS_PROVIDER", "auto"),
        sarvam_api_key=os.getenv("SARVAM_API_KEY", ""),
        sarvam_base_url=os.getenv("SARVAM_BASE_URL", "https://api.sarvam.ai").rstrip("/"),
        bhashini_api_key=os.getenv("BHASHINI_API_KEY", ""),
        bhashini_base_url=os.getenv("BHASHINI_BASE_URL", "https://dhruva-api.bhashini.gov.in").rstrip("/"),
        tracking_stage_seconds=_int("TRACKING_STAGE_SECONDS", 30),
    )

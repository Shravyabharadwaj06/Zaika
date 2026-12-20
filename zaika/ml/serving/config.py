import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str | None
    gemini_model: str


def is_gemini_configured(settings: Settings) -> bool:
    api_key = (settings.gemini_api_key or "").strip()
    model = (settings.gemini_model or "").strip()
    return bool(
        api_key
        and api_key.casefold() != "your-gemini-api-key"
        and model
        and model.casefold() != "your-gemini-model"
    )


def get_settings() -> Settings:
    load_dotenv()
    return Settings(
        gemini_api_key=os.getenv("GEMINI_API_KEY"),
        gemini_model=os.getenv("GEMINI_MODEL", "your-gemini-model"),
    )

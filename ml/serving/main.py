from fastapi import FastAPI

from .config import get_settings, is_gemini_configured
from .engine import predict as predict_nlu
from .schemas import PredictRequest, PredictResponse

app = FastAPI(
    title="Zaika ML Serving API",
    description="Multilingual food-ordering NLU model service.",
    version="1.0.0",
)


@app.get("/health")
def health() -> dict[str, str | bool]:
    settings = get_settings()
    configured = is_gemini_configured(settings)
    return {
        "status": "ok",
        "model_version": settings.gemini_model if configured else "rule-based-fallback",
        "gemini_configured": configured,
    }


@app.post("/predict", response_model=PredictResponse)
def predict_route(request: PredictRequest) -> PredictResponse:
    return PredictResponse.model_validate(predict_nlu(request))

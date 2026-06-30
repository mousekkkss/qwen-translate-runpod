from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .config import SETTINGS
from .translator import TranslationError, translate_payload, translator


class TranslationRequest(BaseModel):
    text: str = Field(..., description="Text to translate")
    source_lang: str = "auto"
    target_lang: str = "English"
    instructions: Optional[str] = None
    glossary: Optional[Dict[str, str]] = None
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None
    top_p: Optional[float] = None
    top_k: Optional[int] = None
    min_p: Optional[float] = None


app = FastAPI(title="Qwen Translation Service", version="1.0.0")


@app.on_event("startup")
def startup() -> None:
    if SETTINGS.preload_model:
        translator.load()


@app.get("/health")
def health() -> Dict[str, Any]:
    return translator.health()


@app.post("/translate")
def translate(request: TranslationRequest) -> Dict[str, Any]:
    try:
        return translate_payload(request.model_dump(exclude_none=True))
    except TranslationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/runpod")
def runpod_compatible(job: Dict[str, Any]) -> Dict[str, Any]:
    try:
        return translate_payload(job.get("input") or job)
    except TranslationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

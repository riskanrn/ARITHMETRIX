import os
import sys

import httpx
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
GAME_DIR = PROJECT_ROOT / "ARITHMETRIX_Game"
sys.path.insert(0, str(GAME_DIR))

load_dotenv(BACKEND_DIR / ".env")

from game.ai_question_specs import InvalidQuestionSpec, QuestionSpecBuilder
from ai_backend.ai_provider import OllamaProvider, create_provider
from ai_backend.history_store import QuestionHistoryStore


app = FastAPI(
    title="ARITHMETRIX AI Question Service",
    version="1.0.0",
    description="Python backend for validated AI-generated math questions.",
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ALLOW_ORIGINS", "*").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins or ["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

history_store = QuestionHistoryStore(BACKEND_DIR / "data" / "question_history.sqlite3")


class QuestionRequest(BaseModel):
    category: Literal["arithmetic", "fraction", "geometry"]
    difficulty: Literal["Easy", "Medium", "Hard"]
    session_id: str = Field(
        min_length=8,
        max_length=128,
        description="Stable local player profile ID retained across game runs.",
    )
    recent_fingerprints: list[str] = Field(default_factory=list, max_length=100)
    recent_prompts: list[str] = Field(default_factory=list, max_length=50)


def get_provider():
    try:
        return create_provider()
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error))


@app.get("/health")
async def health():
    provider = get_provider()
    provider_name = os.getenv("AI_PROVIDER", "ollama").strip().lower()
    model_name = (
        os.getenv("OLLAMA_MODEL", "").strip()
        or os.getenv("AI_MODEL", "")
    )

    if isinstance(provider, OllamaProvider):
        check = await provider.check_connection()
        ai_enabled = bool(check["reachable"] and check["model_available"])
        return {
            "status": "ok",
            "ai_enabled": ai_enabled,
            "provider": "ollama",
            "model": provider.model,
            "ollama_reachable": check["reachable"],
            "model_available": check["model_available"],
            "message": check["message"],
            "installed_models": check.get("installed_models", []),
        }

    if provider is not None:
        message = f"{provider.provider_label} provider configured."
    elif provider_name in ("gemini", "google", "google_gemini"):
        message = (
            "Gemini is selected, but GEMINI_API_KEY is missing. "
            "Offline questions remain available."
        )
    else:
        message = (
            "AI provider is disabled or not configured; "
            "the game should use offline questions."
        )

    return {
        "status": "ok",
        "ai_enabled": provider is not None,
        "provider": provider_name,
        "model": model_name,
        "message": message,
    }


@app.post("/api/questions/generate")
async def generate_question(request: QuestionRequest):
    provider = get_provider()
    if provider is None:
        raise HTTPException(
            status_code=503,
            detail="AI provider is unavailable or disabled. Use offline fallback.",
        )

    recent = set(request.recent_fingerprints)
    recent.update(history_store.recent(request.session_id, limit=80))
    recent_prompts = list(request.recent_prompts[-30:])
    for prompt in history_store.recent_prompts(request.session_id, limit=30):
        if prompt and prompt not in recent_prompts:
            recent_prompts.append(prompt)
    last_error = None

    # Retry malformed or duplicate generations. The answer is always calculated
    # by Python's shared QuestionSpecBuilder, never accepted from the AI model.
    for _ in range(5):
        try:
            spec = await provider.generate_spec(
                request.category,
                request.difficulty,
                list(recent),
                recent_prompts,
            )
            question = QuestionSpecBuilder.build(
                request.category,
                request.difficulty,
                spec,
            )
            if question.fingerprint in recent or history_store.has_seen(
                request.session_id, question.fingerprint
            ):
                recent.add(question.fingerprint)
                if question.prompt not in recent_prompts:
                    recent_prompts.append(question.prompt)
                continue

            history_store.remember(
                request.session_id,
                question.fingerprint,
                request.category,
                request.difficulty,
                question.prompt,
            )
            return {
                "spec": spec,
                "fingerprint": question.fingerprint,
                "prompt": question.prompt,
                "options": question.options,
                "answer": question.answer,
                "category": question.category,
                "explanation": question.explanation,
                "source": "AI",
            }
        except (InvalidQuestionSpec, KeyError, TypeError, ValueError) as error:
            last_error = str(error)
        except httpx.HTTPError as error:
            raise HTTPException(
                status_code=502,
                detail=f"AI provider request failed: {error.__class__.__name__}",
            ) from error

    if last_error:
        raise HTTPException(
            status_code=422,
            detail=f"AI could not provide a valid new question: {last_error}",
        )
    raise HTTPException(
        status_code=409,
        detail="A non-duplicate question could not be generated. Use offline fallback.",
    )

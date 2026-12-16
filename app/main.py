"""FastAPI entrypoint serving SwasthyaDesk UI, 3D explainer, and voice API.

WHY THIS FILE EXISTS:
A browser MUST NEVER hold `GNANI_API_KEY` or `SUBQ_API_KEY`. FastAPI acts as a
secure backend proxy: Chrome sends recorded audio here, FastAPI delegates to
our reusable `VoiceTurnPipeline`, and Chrome receives only transcript + audio.
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import httpx
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import MissingSecretError, Settings, get_settings
from app.pipeline import VoiceTurnPipeline, build_default_pipeline

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"
SAMPLE_DIR = ROOT_DIR / "sample_data"

app = FastAPI(
    title="SwasthyaDesk Voice AI (Milestone 1)",
    version="0.1.0",
    description="Learner-first real-time AI voice assistant — M1 basic voice loop.",
)

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
if SAMPLE_DIR.exists():
    app.mount("/sample_data", StaticFiles(directory=str(SAMPLE_DIR)), name="sample_data")


def build_pipeline(settings: Settings) -> VoiceTurnPipeline:
    """Wrap our reusable pipeline factory with FastAPI 503 error reporting."""
    try:
        return build_default_pipeline(settings)
    except MissingSecretError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/")
async def home() -> FileResponse:
    """Serve the push-to-talk Chrome voice UI."""
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/explainer")
async def explainer() -> FileResponse:
    """Serve the interactive 3D architecture & learning explainer."""
    return FileResponse(FRONTEND_DIR / "explainer.html")


@app.get("/health")
async def health() -> dict[str, str]:
    """Simple liveness probe used by smoke tests and uptime checks."""
    return {"status": "ok", "milestone": "m1"}


@app.get("/api/v1/capabilities")
async def capabilities() -> dict[str, object]:
    """Report active non-secret config so learners see what models are wired."""
    return get_settings().public_summary()


@app.post("/api/v1/voice-turn")
async def voice_turn(
    audio: Annotated[UploadFile, File(description="16 kHz mono WAV clip recorded in Chrome")],
    language_code: Annotated[str, Form()] = "indic-auto",
) -> dict[str, object]:
    """Run one complete M1 turn: audio WAV -> Gnani STT -> SubQ LLM -> Gnani TTS."""
    audio_bytes = await audio.read()
    if len(audio_bytes) < 44:
        raise HTTPException(
            status_code=400,
            detail="Audio clip is empty or shorter than WAV header.",
        )
    # Guard against accidental massive uploads (Gnani REST STT caps clips at 30s).
    if len(audio_bytes) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Audio clip exceeds 5 MB M1 turn limit.")

    pipeline = build_pipeline(get_settings())
    try:
        result = await pipeline.run_turn(audio_bytes, language_code=language_code)
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Upstream speech API error ({exc.response.status_code}). Check .env key/quota.",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Voice pipeline error: {type(exc).__name__}",
        ) from exc

    return result.to_json_dict()

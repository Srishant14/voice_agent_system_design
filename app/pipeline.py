"""Milestone 1 turn-based voice orchestrator (`STT -> SubQ LLM -> TTS`).

WHY THIS FILE EXISTS:
Separating orchestration + factory wiring from FastAPI HTTP routes makes our
pipeline 100% reusable across the web API, CLI probes, benchmarks, and pytest.
Notice M1 is intentionally stateless per turn; multi-turn memory arrives in M4.
"""

from __future__ import annotations

import base64
import time
from dataclasses import asdict, dataclass

from app.config import Settings
from app.llm import LLMProvider, SubQLLM
from app.speech import GnaniSTT, GnaniTTS, STTProvider, TTSProvider


@dataclass(slots=True)
class TurnMetrics:
    """Measured wall-clock timing and token counts for one voice turn."""

    stt_ms: float
    llm_ms: float
    tts_ms: float
    total_ms: float
    input_tokens: int
    output_tokens: int
    llm_model: str


@dataclass(slots=True)
class VoiceTurnOutput:
    """Complete result returned to callers after one voice turn."""

    transcript: str
    detected_language: str
    reply_text: str
    audio_base64: str
    audio_content_type: str
    metrics: TurnMetrics

    def to_json_dict(self) -> dict[str, object]:
        """Serialize output into clean JSON for FastAPI."""
        return {
            "transcript": self.transcript,
            "detected_language": self.detected_language,
            "reply_text": self.reply_text,
            "audio_base64": self.audio_base64,
            "audio_content_type": self.audio_content_type,
            "metrics": asdict(self.metrics),
        }


class VoiceTurnPipeline:
    """Synchronous M1 pipeline: wait for full STT -> full LLM -> full TTS.

    Notice the deliberate bottleneck here: stage 2 cannot begin until stage 1 finishes,
    and stage 3 cannot begin until stage 2 finishes. Measuring this pain honestly in
    M1 sets up our dramatic streaming speedup in Milestone 2!
    """

    def __init__(self, stt: STTProvider, llm: LLMProvider, tts: TTSProvider) -> None:
        self.stt = stt
        self.llm = llm
        self.tts = tts

    async def run_turn(
        self, audio_wav: bytes, language_code: str = "indic-auto"
    ) -> VoiceTurnOutput:
        """Process one uploaded WAV audio clip end-to-end with stage timing."""
        t_start = time.perf_counter()

        # Stage 1: Speech-to-Text
        t0 = time.perf_counter()
        stt_result = await self.stt.transcribe(audio_wav, language_code=language_code)
        stt_ms = (time.perf_counter() - t0) * 1000.0

        # Guard empty/silent mic captures instead of burning an LLM call.
        if not stt_result.text:
            fallback_text = "I could not hear anything clearly. Please hold the button and speak."
            t_tts0 = time.perf_counter()
            tts_result = await self.tts.synthesize(fallback_text, language_code=language_code)
            tts_ms = (time.perf_counter() - t_tts0) * 1000.0
            total_ms = (time.perf_counter() - t_start) * 1000.0
            return VoiceTurnOutput(
                transcript="",
                detected_language=stt_result.language,
                reply_text=fallback_text,
                audio_base64=base64.b64encode(tts_result.audio_bytes).decode("ascii"),
                audio_content_type=tts_result.content_type,
                metrics=TurnMetrics(
                    stt_ms=round(stt_ms, 1),
                    llm_ms=0.0,
                    tts_ms=round(tts_ms, 1),
                    total_ms=round(total_ms, 1),
                    input_tokens=0,
                    output_tokens=0,
                    llm_model="skipped-empty-stt",
                ),
            )

        # Stage 2: SubQ LLM
        t1 = time.perf_counter()
        llm_reply = await self.llm.generate(stt_result.text, language_hint=stt_result.language)
        llm_ms = (time.perf_counter() - t1) * 1000.0

        # Stage 3: Text-to-Speech
        t2 = time.perf_counter()
        tts_result = await self.tts.synthesize(llm_reply.text, language_code=stt_result.language)
        tts_ms = (time.perf_counter() - t2) * 1000.0

        total_ms = (time.perf_counter() - t_start) * 1000.0
        return VoiceTurnOutput(
            transcript=stt_result.text,
            detected_language=stt_result.language,
            reply_text=llm_reply.text,
            audio_base64=base64.b64encode(tts_result.audio_bytes).decode("ascii"),
            audio_content_type=tts_result.content_type,
            metrics=TurnMetrics(
                stt_ms=round(stt_ms, 1),
                llm_ms=round(llm_ms, 1),
                tts_ms=round(tts_ms, 1),
                total_ms=round(total_ms, 1),
                input_tokens=llm_reply.input_tokens,
                output_tokens=llm_reply.output_tokens,
                llm_model=llm_reply.model,
            ),
        )


def build_default_pipeline(settings: Settings) -> VoiceTurnPipeline:
    """Reusable factory building Gnani STT/TTS + SubQ LLM from validated Settings."""
    gnani_key = settings.require_secret("gnani_api_key", "GNANI_API_KEY")
    subq_key = settings.require_secret("subq_api_key", "SUBQ_API_KEY")
    return VoiceTurnPipeline(
        stt=GnaniSTT(
            api_key=gnani_key,
            base_url=settings.gnani_base_url,
            model=settings.gnani_stt_model,
            timeout_s=settings.request_timeout_s,
        ),
        llm=SubQLLM(
            api_key=subq_key,
            base_url=settings.subq_base_url,
            model=settings.subq_model,
            reasoning_effort=settings.subq_reasoning_effort,
            timeout_s=settings.request_timeout_s,
        ),
        tts=GnaniTTS(
            api_key=gnani_key,
            base_url=settings.gnani_base_url,
            model=settings.gnani_tts_model,
            voice=settings.gnani_tts_voice,
            timeout_s=settings.request_timeout_s,
        ),
    )

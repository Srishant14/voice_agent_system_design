"""Speech-to-Text (STT) and Text-to-Speech (TTS) protocols + Gnani adapters.

WHY THIS FILE EXISTS:
We define tiny `Protocol` interfaces (`STTProvider`, `TTSProvider`) BEFORE
implementing `GnaniSTT` and `GnaniTTS`. That way, the voice pipeline depends on
abstract contracts (Dependency Inversion Principle), never directly on Gnani.
Swapping or adding a fallback speech provider in M6 takes one new class.
"""

from __future__ import annotations

import base64
import io
import struct
from dataclasses import dataclass
from typing import Protocol

import httpx


@dataclass(slots=True)
class TranscriptResult:
    """Structured output returned by any STT provider."""

    text: str
    language: str
    provider: str = "gnani"


@dataclass(slots=True)
class TTSAudio:
    """Synthesized speech bytes returned by any TTS provider."""

    audio_bytes: bytes
    content_type: str
    provider: str = "gnani"


class STTProvider(Protocol):
    """Contract every Speech-to-Text adapter must satisfy."""

    async def transcribe(self, audio_wav: bytes, language_code: str) -> TranscriptResult: ...


class TTSProvider(Protocol):
    """Contract every Text-to-Speech adapter must satisfy."""

    async def synthesize(self, text: str, language_code: str) -> TTSAudio: ...


def encode_pcm16_to_wav(pcm_bytes: bytes, sample_rate: int = 16000) -> bytes:
    """Wrap raw 16-bit mono PCM samples in a standard 44-byte RIFF/WAVE header.

    Useful for unit tests and for browsers/tools sending raw PCM frames.
    """
    buf = io.BytesIO()
    num_channels = 1
    bits_per_sample = 16
    byte_rate = sample_rate * num_channels * bits_per_sample // 8
    block_align = num_channels * bits_per_sample // 8
    data_size = len(pcm_bytes)

    buf.write(b"RIFF")
    buf.write(struct.pack("<I", 36 + data_size))
    buf.write(b"WAVEfmt ")
    buf.write(struct.pack("<IHHIIHH", 16, 1, num_channels, sample_rate, byte_rate, block_align, 16))
    buf.write(b"data")
    buf.write(struct.pack("<I", data_size))
    buf.write(pcm_bytes)
    return buf.getvalue()


class GnaniSTT:
    """Gnani Vachana REST STT adapter (`POST /stt/v3`, Prisma v3.0).

    Note: In M1 we upload one complete clip per push-to-talk turn (up to 30s).
    In M2 we upgrade to continuous WebSocket audio streaming (`wss://.../stt/v3/stream`).
    """

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.vachana.ai",
        model: str = "prisma-v3.0",
        timeout_s: float = 30.0,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_s = timeout_s

    async def transcribe(self, audio_wav: bytes, language_code: str) -> TranscriptResult:
        """Send a WAV clip to Gnani Prisma STT and return extracted text."""
        url = f"{self.base_url}/stt/v3"
        headers = {"X-API-Key-ID": self.api_key}
        files = {"audio_file": ("recording.wav", audio_wav, "audio/wav")}
        # Use `codemix` output style so Hinglish (e.g. "fasting sugar test kab hai") reads clearly.
        data = {
            "model": self.model,
            "language_code": language_code,
            "output_style": "codemix",
        }
        async with httpx.AsyncClient(timeout=self.timeout_s) as client:
            resp = await client.post(url, headers=headers, files=files, data=data)
            resp.raise_for_status()
            payload = resp.json()

        transcript = (payload.get("transcript") or payload.get("text") or "").strip()
        detected_lang = str(payload.get("language_code") or language_code)
        return TranscriptResult(text=transcript, language=detected_lang, provider="gnani")


class GnaniTTS:
    """Gnani Vachana REST TTS adapter (`POST /api/v1/tts/inference`, Timbre v3.0)."""

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.vachana.ai",
        model: str = "timbre-v3.0",
        voice: str = "Shivani",
        timeout_s: float = 30.0,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.voice = voice
        self.timeout_s = timeout_s

    async def synthesize(self, text: str, language_code: str) -> TTSAudio:
        """Convert assistant text into WAV audio using Gnani Timbre."""
        # Gnani TTS expects an explicit locale like `hi-IN` or `en-IN` rather than `indic-auto`.
        tts_lang = "hi-IN" if language_code in {"indic-auto", "auto"} else language_code
        url = f"{self.base_url}/api/v1/tts/inference"
        headers = {
            "X-API-Key-ID": self.api_key,
            "Content-Type": "application/json",
        }
        body = {
            "text": text,
            "voice": self.voice,
            "model": self.model,
            "language": tts_lang,
            "audio_config": {
                "sample_rate": 16000,
                "container": "wav",
                "encoding": "linear_pcm",
            },
        }
        async with httpx.AsyncClient(timeout=self.timeout_s) as client:
            resp = await client.post(url, headers=headers, json=body)
            resp.raise_for_status()

        content_type = resp.headers.get("content-type", "audio/wav")
        if "application/json" in content_type:
            # Defensive fallback in case an endpoint revision wraps base64 audio in JSON.
            audio_b64 = resp.json().get("audio", "")
            audio_bytes = base64.b64decode(audio_b64)
            content_type = "audio/wav"
        else:
            audio_bytes = resp.content

        return TTSAudio(audio_bytes=audio_bytes, content_type=content_type, provider="gnani")

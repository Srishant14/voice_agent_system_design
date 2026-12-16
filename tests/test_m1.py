"""Milestone 1 unit tests and end-to-end FastAPI smoke test.

Notice we use deterministic fake providers in `test_voice_turn_smoke_e2e` so CI
can prove the entire audio -> STT -> SubQ -> TTS -> JSON response loop works
without spending real API credits or requiring keys in GitHub Actions.
"""

from __future__ import annotations

import base64
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import MissingSecretError, Settings
from app.llm import SubQLLM
from app.main import app, build_pipeline
from app.pipeline import VoiceTurnPipeline, build_default_pipeline
from app.speech import TranscriptResult, TTSAudio, encode_pcm16_to_wav
from scripts.check_repo import scan_for_secrets


class FakeSTT:
    async def transcribe(self, audio_wav: bytes, language_code: str) -> TranscriptResult:
        assert audio_wav.startswith(b"RIFF")
        return TranscriptResult(
            text="Kal fasting sugar test ke liye khali pet aana hai kya?",
            language=language_code,
        )


class FakeLLM:
    async def generate(self, user_text: str, language_hint: str):
        from app.llm import LLMReply

        return LLMReply(
            text="Haan ji, fasting sugar ke liye eight to twelve hours khali pet aana hota hai.",
            model="subq-savant-1.4",
            input_tokens=42,
            output_tokens=24,
        )


class FakeTTS:
    async def synthesize(self, text: str, language_code: str) -> TTSAudio:
        wav = encode_pcm16_to_wav(b"\x00\x00" * 160, sample_rate=16000)
        return TTSAudio(audio_bytes=wav, content_type="audio/wav")


def test_settings_masks_secrets() -> None:
    s = Settings(gnani_api_key="demo_gnani_secret", subq_api_key="demo_subq_secret")  # type: ignore[arg-type]
    text_repr = repr(s)
    assert "demo_gnani_secret" not in text_repr
    assert "demo_subq_secret" not in text_repr
    summary = s.public_summary()
    assert summary["llm_provider"] == "SubQ"
    assert summary["gnani_configured"] is True


def test_subq_payload_respects_api_constraints() -> None:
    llm = SubQLLM(api_key="dummy", model="subq-savant-1.4", reasoning_effort="low")
    payload = llm.build_request_kwargs("Clinic kab khulta hai?", "indic-auto")
    assert payload["temperature"] == 1
    assert payload["reasoning_effort"] == "low"
    assert payload["model"] == "subq-savant-1.4"
    # Ensure enough token headroom for SubQ reasoning + non-English Indic scripts.
    assert int(payload["max_tokens"]) >= 600  # type: ignore[arg-type]


def test_wav_header_encoder() -> None:
    pcm = b"\x01\x00" * 100
    wav = encode_pcm16_to_wav(pcm, sample_rate=16000)
    assert wav[:4] == b"RIFF"
    assert wav[8:12] == b"WAVE"
    assert len(wav) == 44 + len(pcm)


def test_secret_scanner_catches_leak(tmp_path: Path) -> None:
    bad_file = tmp_path / "leaky.py"
    synthetic_leak = "AIza" + "FakeKeyValue1234567890" * 2
    bad_file.write_text(f'API_KEY = "{synthetic_leak}"\n', encoding="utf-8")
    assert len(scan_for_secrets([bad_file])) == 1
    clean_file = tmp_path / "clean.py"
    clean_file.write_text('API_KEY = os.environ["GEMINI_API_KEY"]\n', encoding="utf-8")
    assert scan_for_secrets([clean_file]) == []


def test_voice_turn_smoke_e2e(monkeypatch) -> None:
    """End-to-end smoke test through FastAPI multipart upload -> pipeline -> JSON reply."""
    fake_pipeline = VoiceTurnPipeline(stt=FakeSTT(), llm=FakeLLM(), tts=FakeTTS())
    monkeypatch.setattr("app.main.build_pipeline", lambda _settings: fake_pipeline)

    client = TestClient(app)
    assert client.get("/").status_code == 200
    assert client.get("/explainer").status_code == 200
    assert client.get("/api/v1/capabilities").status_code == 200
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["milestone"] == "m1"

    wav_input = encode_pcm16_to_wav(b"\x00\x00" * 320, sample_rate=16000)
    resp = client.post(
        "/api/v1/voice-turn",
        files={"audio": ("mic.wav", wav_input, "audio/wav")},
        data={"language_code": "indic-auto"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "fasting sugar test" in data["transcript"]
    assert "eight to twelve hours" in data["reply_text"]
    assert base64.b64decode(data["audio_base64"]).startswith(b"RIFF")
    assert data["metrics"]["total_ms"] >= 0.0
    assert data["metrics"]["llm_model"] == "subq-savant-1.4"


def test_missing_keys_fail_safely() -> None:
    from fastapi import HTTPException

    empty = Settings(gnani_api_key=None, subq_api_key=None, _env_file=None)
    try:
        build_default_pipeline(empty)
    except MissingSecretError as exc:
        assert "GNANI_API_KEY" in str(exc)
    else:
        raise AssertionError("Expected MissingSecretError when keys are absent")

    try:
        build_pipeline(empty)
    except HTTPException as exc:
        assert exc.status_code == 503
    else:
        raise AssertionError("Expected HTTPException when keys are absent")

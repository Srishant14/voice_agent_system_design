# ADR 0002: SubQ-Only LLM in M1 and Server-Side Gnani Audio Proxy

- **Status:** Accepted (Milestone 1)
- **Date:** 2026-12-16

## Context

We have API keys for Gnani AI (Indian-language STT/TTS), SubQ (`subq-savant-1.4`), and Gemini. In addition:
1. Browser clients (`Chrome`) cannot safely hold API keys and cannot attach custom `X-API-Key-ID` headers to native browser WebSockets.
2. SubQ's docs show non-standard OpenAI-compatible constraints (`temperature` fixed at `1`; always-on reasoning configurable via `reasoning_effort`).

## Decision

1. **Server-Side Trust Boundary (`app/main.py`):** Chrome sends `16 kHz` WAV audio strictly to FastAPI (`POST /api/v1/voice-turn`). FastAPI loads `GNANI_API_KEY` and `SUBQ_API_KEY` via Pydantic `SecretStr` from `.gitignore`-protected `.env` and proxies all speech and LLM calls.
2. **SubQ-Only LLM in M1 (`app/llm.py`):** Stick to `subq-savant-1.4` (`https://api.subq.ai/v1`) in M1 with `reasoning_effort="low"` and `temperature=1` so learners master a clean single-provider baseline first. Gemini Flash-Lite and local Laya routing arrive in M3 (`L0–L3`) so we can measure real before/after TTFA and cost improvements.
3. **REST Upload in M1, Streaming WebSockets in M2:** M1 uses Gnani REST (`POST /stt/v3` with `output_style=codemix` and `POST /api/v1/tts/inference`) to establish our synchronous latency baseline before upgrading to WebSocket streaming + barge-in in M2.

## Consequences

- **Positive:** Zero secrets ever reach the browser; `scripts/check_repo.py --scan` enforces secret hygiene in pre-commit and CI.
- **Known Limitation:** Always-on reasoning on `subq-savant-1.4` adds thinking latency even at `reasoning_effort="low"`; M1 measures this honestly, motivating M2 streaming and M3 fast-tier routing.

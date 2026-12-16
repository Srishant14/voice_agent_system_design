# Repository File Map (`FILE_MAP.md`)

A complete guide to every file and folder in **SwasthyaDesk**, designed so a learner cloning this repo knows exactly what to read and in what order.

## Recommended Reading Order for Beginners (Milestone 1)

1. [README.md](../../README.md) — Overview, diagram, and 5-minute setup
2. [docs/milestones/M1/README.md](milestones/M1/README.md) — M1 checklist, commands, and measured numbers
3. [learn.md](../../learn.md) — System design concepts, 3-line Python summaries, and quiz questions
4. [app/config.py](../../app/config.py) — How `.env` secrets load safely
5. [app/speech.py](../../app/speech.py) — Audio WAV framing + Gnani STT & TTS adapters
6. [app/llm.py](../../app/llm.py) — `LLMProvider` contract + SubQ adapter + voice-first prompt
7. [app/pipeline.py](../../app/pipeline.py) — Synchronous `STT -> LLM -> TTS` turn loop + timing
8. [app/main.py](../../app/main.py) — FastAPI routes & backend security proxy
9. [frontend/app.js](../../frontend/app.js) & [frontend/explainer.html](../../frontend/explainer.html) — Chrome mic resampling & interactive 3D explainer

## Complete File & Folder Table

| Path | Purpose | Introduced | Stability |
|---|---|---|---|
| `.gitignore` | Blocks `.env`, `.venv/`, caches, and recorded audio from Git | M1 | Stable |
| `.env.example` | Safe template showing required env variables (`GNANI_API_KEY`, `SUBQ_API_KEY`) | M1 | Grows in M3/M7 |
| `.pre-commit-config.yaml` | Local pre-commit hook running secret scan + Ruff | M1 | Stable |
| `.github/workflows/ci.yml` | GitHub Actions CI running secret scan, Ruff, and Pytest | M1 | Stable |
| `pyproject.toml` | Python `3.13` dependencies (`uv`) plus Ruff & Pytest settings | M1 | Grows per milestone |
| `LICENSE`, `CONTRIBUTING.md` | MIT license & beginner reading/contribution guide | M1 | Stable |
| `app/config.py` | Pydantic `BaseSettings` with `SecretStr` masking | M1 | Grows in M3/M7 |
| `app/speech.py` | `STTProvider`/`TTSProvider` protocols, WAV encoder, Gnani REST adapters | M1 | Upgraded to streaming WS in M2 |
| `app/llm.py` | `LLMProvider` protocol, `SubQLLM` adapter, SwasthyaDesk system prompt | M1 | Extended with Gemini & Router in M3 |
| `app/pipeline.py` | `VoiceTurnPipeline` orchestrator + `TurnMetrics` timings | M1 | Upgraded to streaming + spans in M2 |
| `app/main.py` | FastAPI proxy serving UI, `/explainer`, `/health`, `/api/v1/voice-turn` | M1 | Extended with WS/WebRTC in M2 |
| `frontend/index.html` | Push-to-talk Chrome voice console & latency waterfall bars | M1 | Extended in M2–M3 |
| `frontend/app.js` | Chrome `AudioContext` 16 kHz mono WAV recorder + playback | M1 | Upgraded to live streaming in M2 |
| `frontend/explainer.html` | Interactive Three.js 3D architecture + 2D SVG fallback + latency simulator | M1 | Grows M1–M8 |
| `scripts/check_repo.py` | `--scan` secret leak scanner + `--live` `.env` provider probe | M1 | Extended per milestone |
| `tests/test_m1.py` | Unit tests + deterministic FastAPI E2E smoke test | M1 | Stable M1 baseline |
| `docs/adr/0001-*.md`, `0002-*.md` | Architecture Decision Records explaining M1 choices | M1 | Immutable history |
| `sample_data/hinglish_fasting_query.wav` | Reproducible synthetic Hinglish clinic test clip (zero personal audio) | M1 | Stable |
| `docs/diagrams/m1/*` | Archify validated architecture + measured latency waterfall (`HTML` + `PNG`/`SVG`) | M1 | Stable M1 snapshot |
| `docs/screenshots/m1/*` | Real browser screenshots of live voice turn latency & 3D explainer | M1 | Stable M1 snapshot |
| `docs/milestones/README.md` | Milestone navigation hub (`git checkout <tag>` index for M1–M8) | M1 | Updated per milestone |
| `docs/milestones/M1/README.md` | Milestone 1 guide, checklist, problems log, and results | M1 | Frozen on M1 tag |
| `README.md`, `CHECKLIST.md`, `learn.md` | Root overview, Master Checklist (A–G), and living learning guide | M1 | Updated every milestone |
| `docs/JOURNEY.md`, `docs/RESUME_AND_INTERVIEW.md` | Honest project changelog, resume bullets, pitches, and 15 Q&As | M1 | Updated every milestone |

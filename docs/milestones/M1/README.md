# Milestone 1: Basic Voice Loop & Repo Hygiene (`m1-basic-voice-loop`)

> **Status:** ✅ Complete (Code, Tests, CI, Visuals & Live `.env` Verification Done)  
> **Domain:** **SwasthyaDesk** — Multilingual Clinic Receptionist, Diagnostic Test-Prep & Medication-Safety Voice Assistant (English + Hindi + Hinglish)  
> **Goal:** Build a clean, secret-safe, runnable end-to-end push-to-talk voice loop (`Chrome Mic → FastAPI → Gnani STT → SubQ LLM → Gnani TTS → Chrome Speaker`) with provider adapters, baseline per-stage latency tracking, CI/secret-scanning, and interactive 2D + 3D architecture visuals.

---

## What We Completed

- [x] Repo hygiene configured (`.gitignore` blocking `.env` and audio recordings, `.env.example`, `LICENSE`, `CONTRIBUTING.md`, `.pre-commit-config.yaml`, `scripts/check_repo.py --scan`, `.github/workflows/ci.yml`)
- [x] Python `3.13.15` pinned and synced with `uv` (`pyproject.toml`, `app/config.py` via Pydantic Settings)
- [x] Clean, compact 5-file backend implemented with beginner-friendly comments (`app/config.py`, `app/speech.py`, `app/llm.py`, `app/pipeline.py`, `app/main.py`)
- [x] SubQ-only LLM adapter (`subq-savant-1.4`, `temperature=1`, `reasoning_effort="low"`) + Gnani REST STT/TTS adapters (`prisma-v3.0`, `timbre-v3.0`) behind `Protocol` interfaces
- [x] Minimal Chrome push-to-talk frontend working (`frontend/index.html`, `frontend/app.js` with `16 kHz` mono WAV downsampling & playback)
- [x] Interactive Three.js 3D architecture explorer + 2D SVG fallback + latency simulator (`frontend/explainer.html`)
- [x] Archify validated showcase diagram + trace animation + Chrome `visual-check` PNGs generated (`docs/diagrams/m1/architecture.html`)
- [x] Secret scan, Ruff lint/format, and all 6 Pytest unit + E2E smoke tests passing
- [x] Living docs initialized & updated (`learn.md`, `CHECKLIST.md`, `docs/JOURNEY.md`, `docs/FILE_MAP.md`, `docs/RESUME_AND_INTERVIEW.md`, `docs/adr/0001-*.md`, `docs/adr/0002-*.md`, root `README.md`) and tagged `m1-basic-voice-loop`
- [x] Calm `deltaTime`-normalized 3D & 2D explainer animation with click-to-stop rotation, Pause/Play, Step, and Speed (`0.5x`/`1x`/`2x`) controls
- [x] Fixed `max_tokens=700` in `SubQLLM` so shared reasoning tokens + Indic scripts do not cut sentences mid-way (stateless M1 boundary preserved; multi-turn memory starts in M4)
- [x] Live Gnani + SubQ verification passed via `uv run python scripts/check_repo.py --live` with real latencies recorded below

---

## Concept Primer (For Beginners)

Think of a basic voice assistant like a **three-person relay race** passing a baton one runner at a time:
1. **Ear (STT):** Listens to your full sentence after you release the button and transcribes Hindi/English/Hinglish (`Gnani Prisma`).
2. **Brain (LLM):** Reads the transcript and writes 2–3 short spoken sentences (`SubQ Savant`).
3. **Mouth (TTS):** Turns that reply into a spoken `16 kHz` WAV clip (`Gnani Timbre`) and plays it in Chrome.

Keeping Milestone 1 turn-based makes the codebase compact (5 Python files!) and easy to master—and gives us an honest serial baseline before Milestone 2 adds true streaming and barge-in.

---

## Files Touched in Milestone 1

| File / Folder | Purpose |
|---|---|
| `.gitignore`, `.env.example`, `LICENSE`, `CONTRIBUTING.md` | Security & learner onboarding |
| `.pre-commit-config.yaml`, `.github/workflows/ci.yml`, `pyproject.toml` | Ruff lint/format, secret scan, Pytest CI (`uv` Python 3.13) |
| `app/config.py` | Pydantic `BaseSettings` with `SecretStr` masking |
| `app/speech.py` | `STTProvider`, `TTSProvider`, WAV header encoder, `GnaniSTT`, `GnaniTTS` |
| `app/llm.py` | `LLMProvider`, `SubQLLM` (`temperature=1`, `reasoning_effort="low"`), `SWASTHYA_SYSTEM_PROMPT` |
| `app/pipeline.py` | `VoiceTurnPipeline` orchestrator + `TurnMetrics` stage timings |
| `app/main.py` | FastAPI proxy routes (`/`, `/explainer`, `/health`, `/api/v1/capabilities`, `/api/v1/voice-turn`) |
| `frontend/index.html`, `frontend/app.js` | Chrome mic `AudioContext` `16 kHz` WAV recorder & latency bars |
| `frontend/explainer.html` | Interactive Three.js 3D architecture + 2D SVG fallback + waterfall simulator |
| `scripts/check_repo.py` | `--scan` secret scanner & `--live` `.env` provider probe |
| `tests/test_m1.py` | 6 unit + deterministic E2E FastAPI smoke tests |
| `docs/diagrams/m1/*` | Archify validated HTML diagram + trace animation + Chrome screenshots |
| `docs/adr/0001-*.md`, `0002-*.md`, `README.md`, `learn.md`, `CHECKLIST.md`, `docs/*` | Learning book, ADRs, file map, checklist, journey, interview prep |

---

## Files NOT Touched

| Path | Reason |
|---|---|
| Local `.env` | Never created or committed by AI with chat-pasted keys; user populates locally with rotated keys |
| `docs/milestones/M2` … `M8` | Built one milestone at a time |
| `GEMINI_API_KEY` / `routing` / `rag` / `guardrails` | Deferred cleanly to M3–M5 per user instruction |

---

## How to Run and Verify

```powershell
# 1. Automated offline checks (run by CI too)
uv run python scripts/check_repo.py --scan
uv run ruff check .
uv run ruff format --check .
uv run pytest -v

# 2. Live verification (after putting rotated keys into local .env)
Copy-Item .env.example .env
# Paste rotated GNANI_API_KEY and SUBQ_API_KEY into .env
uv run python scripts/check_repo.py --live

# 3. Run web UI & 3D explainer in Chrome
uv run uvicorn app.main:app --reload --port 8000
# Visit http://localhost:8000 and http://localhost:8000/explainer
```

---

## Measured Results Table

| Check / Metric | Before | After / Measured in M1 | Source |
|---|---|---|---|
| **Automated Tests (`pytest`)** | 0 tests | **6 / 6 passed** (`test_m1.py`) | Local run |
| **Lint & Format (`ruff`)** | — | **0 lint / format errors** | Local run |
| **Secret Scan (`check_repo.py --scan`)** | — | **0 secrets found** | Local run |
| **Archify Diagram & Chrome Check** | — | **9 / 9 geometry checks pass**, 0 warnings across 4 viewports | `archify deliver` & `visual-check` |
| **Live Gnani STT Latency (`stt_ms`)** | — | **807.7 ms** (EN ping) / **896.5 ms** (Chrome sample) / **1390.1 ms** (CLI E2E) | `--live` & Chrome UI |
| **Live SubQ Savant LLM Latency (`llm_ms`)** | — | **4706.4 ms** (EN ping) / **10603.8 ms** (Chrome sample) / **23210.5 ms** (Devanagari) | `--live` & Chrome UI |
| **Live Gnani TTS Latency (`tts_ms`)** | — | **1627.0 ms** (EN ping) / **1963.1 ms** (Chrome sample) / **2242.0 ms** (CLI E2E) | `--live` & Chrome UI |
| **Live Total Serial Turn (`total_ms`)** | — | **7141.1 ms** (summed ping) / **13463.4 ms** (Chrome E2E) / **13726.2 ms** (CLI E2E) | `--live` & Chrome UI |

---

## Problems Faced → Root Cause → Fix

1. **Default `python` was `3.10.10`** → `uv python pin 3.13` pinned `3.13.15` cleanly in `.venv`.
2. **Test dummy string triggered our own secret scanner** → Built the synthetic test string dynamically in `tests/test_m1.py` so real scanner rules stay intact.
3. **FastAPI `File(...)` triggered Ruff `B008` and `pytest` missed `app`** → Switched to `Annotated[UploadFile, File(...)]` and added `pythonpath = ["."]` in `pyproject.toml`.
4. **Archify component `sources` & `"SecretStr"` label overlap** → Removed premature `sources` before git SHA existed and placed `"SecretStr"` cleanly at `labelAt: [370, 208]`, passing all 9 showcase checks.

---

## Architecture & Live Latency Visuals

![SwasthyaDesk M1 Archify Diagram](../../diagrams/m1/architecture-dark.png)

![SwasthyaDesk M1 Measured Waterfall](../../diagrams/m1/latency-waterfall-dark.svg)

| Live Chrome Sample Turn (`13,463.4 ms`) | Interactive 3D Architecture Explorer |
|---|---|
| ![M1 Live Turn Screenshot](../../screenshots/m1/01-voice-ui-live-turn.png) | ![M1 3D Explainer Screenshot](../../screenshots/m1/02-explainer-3d.png) |

- **Archify Trace-Animated Diagram:** [docs/diagrams/m1/architecture.html](../../diagrams/m1/architecture.html) — shows browser edge, server `.env` trust boundary, and serial STT → SubQ → TTS flow.
- **Archify Measured Waterfall Diagram:** [docs/diagrams/m1/latency-waterfall.html](../../diagrams/m1/latency-waterfall.html) — visualizes real `13,726.2 ms` E2E sample turn span timings (`1390.1 ms` STT, `10094.1 ms` SubQ LLM, `2242.0 ms` TTS).
- **Interactive 3D Student Explorer:** Open `http://localhost:8000/explainer` to orbit the 3D pipeline, watch calm `deltaTime` voice packets move across stages, click any block for code/risks, and drag waterfall sliders.

---

## Common Mistakes for Learners

1. Running `uvicorn app.api.main:app` instead of `uvicorn app.main:app` (remember M1 kept `app/` compact at 5 files!).
2. Sending Chrome's raw `MediaRecorder` WebM bytes when an STT expects `16 kHz` WAV.
3. Passing `temperature=0.2` to `subq-savant-1.4` (`400` error—SubQ fixes `temperature=1`).

---

## Interview Talking Points

- **Bullet 1:** Built a compact, dependency-inverted FastAPI voice pipeline (`STTProvider`, `LLMProvider`, `TTSProvider`) proxying `16 kHz` Chrome WAV audio to Gnani Prisma/Timbre and SubQ Savant (`m1-basic-voice-loop`).
- **Bullet 2:** Enforced server-side secret isolation (`SecretStr`, `.gitignore`, pre-commit + CI regex secret scanner) so neither `GNANI_API_KEY` nor `SUBQ_API_KEY` can reach browser JS or Git.
- **Bullet 3:** Built deterministic mocked E2E smoke tests (`6/6` passing in CI) plus Archify trace blueprints and a Three.js 3D educational explorer.
- **STAR Story:** *Situation:* Needed a clean baseline bilingual clinic voice bot before adding streaming/routing. *Task:* Build a secret-safe, testable turn loop with SubQ + Gnani without overwhelming learners. *Action:* Resampled audio client-side to `16 kHz` WAV, proxied APIs via FastAPI `Protocol` adapters (`reasoning_effort=low`, `temperature=1`, `max_tokens=700`), and added automated secret-scan CI. *Result:* `6/6` CI tests pass and live sample Hinglish E2E measured **13,463.4 ms** in Chrome (`896.5 ms` STT + `10,603.8 ms` SubQ + `1,963.1 ms` TTS), proving the serial bottleneck M2 will eliminate.

---

## Next Milestone Preview

**M2 — True Streaming, Hand-Written VAD/Barge-In & Live Latency Waterfall:**  
Upgrade from turn-based REST uploads to bidirectional streaming (`Gnani WS STT -> Streaming LLM -> Sentence Chunker -> Streaming TTS`), add hand-written VAD + echo/barge-in cancellation for your Chrome laptop mic, compare WebSocket vs WebRTC, and measure before/after Time-to-First-Audio (TTFA)!

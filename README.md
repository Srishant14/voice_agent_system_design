# SwasthyaDesk — AI System Design Learning Lab (Voice AI)

> **An open, step-by-step AI system design repository for students learning how real-time voice AI systems work from first principles.**  
> **Teaching Domain:** Multilingual Clinic Receptionist & Diagnostic Test-Prep Voice Assistant (English + Hindi + Hinglish).

![Status](https://img.shields.io/badge/Milestone-M1%20Complete-2563eb)
![Python](https://img.shields.io/badge/Python-3.13%20(uv)-3776ab)
![License](https://img.shields.io/badge/License-MIT-10b981)
![Zero Docker](https://img.shields.io/badge/Local%20Setup-Zero%20Docker%20Required-f59e0b)

---

## Latest Architecture Blueprint (Milestone 1)

![SwasthyaDesk M1 Editorial Architecture](docs/diagrams/m1/architecture-editorial.jpg)

*Interactive Archify diagrams:* [Architecture (HTML)](docs/diagrams/m1/architecture.html) · [Measured Latency Waterfall (HTML)](docs/diagrams/m1/latency-waterfall.html)  
*Interactive 3D Student Explorer (Three.js + Waterfall Simulator):* Run the app and open **`http://localhost:8000/explainer`**!

---

## Live Demo & Measured Latency Screenshots (Milestone 1)

| Live Chrome Voice Turn (`13,463.4 ms` Serial Baseline) | Interactive 3D Architecture Explorer |
|---|---|
| ![M1 Live Voice Turn](docs/screenshots/m1/01-voice-ui-live-turn.png) | ![M1 3D Explainer](docs/screenshots/m1/02-explainer-3d.png) |

![M1 Measured Latency Waterfall](docs/diagrams/m1/latency-waterfall-dark.svg)

---

## Why This Repo Exists

Most AI tutorials either stop at a 20-line wrapper script or hide everything inside heavy abstractions. **SwasthyaDesk** is built as a hands-on curriculum for students:
1. **Deep First-Principles Learning:** Every audio, latency, routing, guardrail, and reliability stage is written in small `< 150`-line modules with plain-English explanations, analogies, experiments, and quizzes in [learn.md](learn.md).
2. **Honest Engineering Measurements:** Every milestone logs real bugs hit, root causes, measured before/after numbers (never fabricated), Architecture Decision Records (`docs/adr/`), and git tags (`m1-basic-voice-loop` → `m8-...`).
3. **Built for Beginners:** If you know basic Python and maybe a little LangGraph, you can read the entire M1 codebase in 15 minutes and run it natively with **zero Docker setup**.

---

## Milestone Progress

See [Milestone Navigation Hub](docs/milestones/README.md) to jump straight to any phase (`git checkout <tag>`).

| Milestone | Status | Tag | Guide |
|---|---|---|---|
| **M1:** Basic Turn-Based Voice Loop (`Gnani STT -> SubQ LLM -> Gnani TTS`), CI, Secret Scan, 3D Explorer | ✅ Verified (`6/6` CI tests + live Chrome turn: `13.46 s` serial) | `m1-basic-voice-loop` | [M1 README](docs/milestones/M1/README.md) |
| **M2:** True Streaming, Hand-Written VAD/Barge-In, WebRTC vs WS & Latency Waterfall | ⬜ Next | — | — |
| **M3:** L0–L3 Routing (`Laya` on RTX 4050 + Gemini Flash-Lite + SubQ), Caching & Cost Meter | ⬜ Planned | — | — |
| **M4:** LangGraph State Machine, Hybrid RAG, Confirmation Tools & Nurse Handoff | ⬜ Planned | — | — |
| **M5:** Guardrails, OWASP Top 10 Mapping & 30+ Multilingual Red-Team Suite | ⬜ Planned | — | — |
| **M6:** Reliability, Circuit Breakers, Provider Fallbacks & "Break It" Lab | ⬜ Planned | — | — |
| **M7:** Unified Audio+LLM Tracing, LangSmith Golden Evals, WER & Simulated Callers | ⬜ Planned | — | — |
| **M8:** Concurrent Load Test, Unit Economics, Final 3D Visuals & Design-It-Again | ⬜ Planned | — | — |

---

## 5-Minute Quickstart (Windows / macOS / Linux — Zero Docker)

```powershell
# 1. Install uv if needed, then sync Python 3.13 + dependencies
uv sync --dev

# 2. Create your local .env (NEVER commit .env!) and paste your rotated keys
Copy-Item .env.example .env
# Edit .env and set GNANI_API_KEY and SUBQ_API_KEY

# 3. Verify repo hygiene & unit/smoke tests
uv run python scripts/check_repo.py --scan
uv run pytest

# 4. (Optional after adding .env keys) Probe live Gnani + SubQ endpoints
uv run python scripts/check_repo.py --live

# 5. Start SwasthyaDesk & open Chrome
uv run uvicorn app.main:app --reload --port 8000
```

Then open in Chrome:
- **Voice Assistant UI:** `http://localhost:8000` (Hold Spacebar or click **"Hold to Speak"**)
- **Interactive 3D Architecture & Waterfall Simulator:** `http://localhost:8000/explainer`

---

## What You Will Learn

- **Audio & Latency:** `16 kHz` 16-bit mono PCM/WAV framing in browser Web Audio (`AudioContext`), streaming chunkers, VAD/barge-in, WebRTC vs WebSocket, and per-stage latency waterfalls.
- **Cost Optimization:** Layered routing (`L0` rules → `L1` local GPU `Laya` → `L2` Gemini Flash-Lite → `L3` SubQ Savant `4M` context), semantic/TTS caching, and unit economics.
- **Agents, RAG & Safety:** LangGraph conversation state machines, hybrid retrieval + reranking, confirmation gates, DPDP consent, PII redaction, and 30+ red-team defenses.

---

## Repo Map (M1 — Intentionally Compact!)

| Path | What's Inside |
|---|---|
| `app/config.py` | `.env` loader using Pydantic `SecretStr` (keys masked in logs) |
| `app/speech.py` | `STTProvider`/`TTSProvider` protocols, WAV encoder, Gnani REST adapters |
| `app/llm.py` | `LLMProvider` protocol, SubQ `subq-savant-1.4` adapter & voice-short prompt |
| `app/pipeline.py` | `VoiceTurnPipeline` orchestrator with millisecond stage timings |
| `app/main.py` | FastAPI proxy server (keeps all secrets server-side) |
| `frontend/` | `index.html` + `app.js` (Chrome WAV recorder) + `explainer.html` (Three.js 3D) |
| `scripts/check_repo.py` | `--scan` secret leak guard & `--live` `.env` provider probe |
| `tests/test_m1.py` | Unit tests + deterministic FastAPI E2E smoke test |
| `docs/` | Milestones, ADRs, Archify diagrams, `FILE_MAP.md`, `JOURNEY.md`, `STUDY_QA.md` |

---

## If You Only Know Basic Python — Start Here

1. Read the **Glossary** and **Read This First** table in [learn.md](learn.md).
2. Open [app/pipeline.py](app/pipeline.py) — it is ~110 lines and reads top-to-bottom like plain English (`stt -> llm -> tts`).
3. Explore `http://localhost:8000/explainer` in your browser and click every 3D block to match architecture concepts to exact lines of Python.
4. Follow [CHECKLIST.md](CHECKLIST.md) to track every system design topic we unlock milestone by milestone.

---

## FAQ

- **Why is only SubQ used for the LLM in M1?** To keep M1 simple while establishing a single-model baseline. Multi-model routing (local `Laya` on RTX 4050 + Gemini Flash-Lite + SubQ) arrives in **M3** so we can measure real before/after savings.
- **Do I need Docker?** No! Everything in M1 runs natively via `uv` and Python 3.13.
- **Why does `app.main:app` proxy Gnani & SubQ instead of calling them from JS?** Browsers expose keys to anyone opening DevTools and cannot attach custom `X-API-Key-ID` headers on WebSockets.

---

## License & Credits

Released under the [MIT License](LICENSE). Speech powered by **Gnani AI (Vachana Prisma & Timbre)**; long-context reasoning powered by **SubQ (`subq-savant-1.4`)**.

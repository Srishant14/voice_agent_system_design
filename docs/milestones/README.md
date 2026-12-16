# Milestone Navigation Hub (`docs/milestones/`)

Every milestone in **SwasthyaDesk** follows the exact same clean layout so students and self-learners can jump straight to any phase without wading through clutter.

## How to Jump to Any Milestone

```powershell
# Inspect the exact code, tests, diagrams, and measurements at Milestone 1:
git checkout m1-basic-voice-loop

# Return to the latest milestone on main:
git checkout main
```

## What Every Milestone Folder Contains

- `docs/milestones/MN/README.md` — Goal, checklist, files touched/not touched, copy-paste commands, **measured results table**, problems → fixes log, and key system design takeaways.
- `docs/diagrams/mN/` — Archify validated interactive architecture/waterfall HTML diagrams + clean exported images.
- `docs/screenshots/mN/` — Real screenshots from browser tests and live latency runs for that milestone.
- `tests/test_mN.py` — Deterministic offline unit + smoke tests for that milestone.

## Milestone Index

| Milestone | Status | Git Tag | Focus & Key System Design Unlock |
|---|---|---|---|
| **[M1 — Basic Voice Loop](M1/README.md)** | ✅ Complete | `m1-basic-voice-loop` | Secret hygiene, `16 kHz` WAV framing, backend proxy, `Protocol` adapters, live Hinglish & Hindi latency baseline |
| **M2 — Streaming & Barge-In** | ⬜ Next | `m2-streaming-barge-in` | Streaming STT/LLM/TTS, sentence chunker, hand-written VAD + barge-in, WebSocket vs WebRTC, live TTFA waterfall |
| **M3 — Routing & Caching** | ⬜ Planned | `m3-routing-cost` | L0–L3 router (`Laya` on RTX 4050 + Gemini Flash-Lite + SubQ), caches, cost meter, Routing ON vs OFF chart |
| **M4 — Agents, Tools & RAG** | ⬜ Planned | `m4-agents-rag` | LangGraph state machine, short/summary/long-term memory, hybrid RAG + reranking, confirmation tools, nurse handoff |
| **M5 — Guardrails & Red-Team** | ⬜ Planned | `m5-guardrails-redteam` | PII redaction, spotlighting, canary tokens, OWASP Top 10, 30+ multilingual red-team suite |
| **M6 — Reliability & Fallbacks** | ⬜ Planned | `m6-reliability-fallbacks` | Retries with jitter, circuit breakers, provider fallback chains, SLI/SLO budgets, Break-It lab |
| **M7 — Tracing & Evals** | ⬜ Planned | `m7-tracing-evals` | Unified audio+LLM tracing, LangSmith prompt/golden evals, STT WER, simulated AI callers |
| **M8 — Load Test & Polish** | ⬜ Planned | `m8-production-polish` | Concurrent load testing, final unit economics, M1–M8 3D explainer, "Design It Again" blueprint |

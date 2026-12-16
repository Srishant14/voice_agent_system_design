# Master System Design Checklist

**Status Legend:** `⬜` Not started | `🟦` Explained only | `🟨` Demoed | `✅` Implemented & verified  
**Priority Legend:** `🟢` Essential | `🟡` Important | `🔴` Advanced

---

## A. Voice and Latency

| Priority | Status | Item | Code / Docs Link |
|---|---|---|---|
| 🟢 | 🟨 | Baseline turn voice loop (M1) → upgrades to full streaming STT/LLM/TTS + chunker (M2) | [pipeline.py](app/pipeline.py), [learn.md](learn.md#1-the-synchronous-voice-loop-vs-streaming) |
| 🟢 | ⬜ | WebRTC / live WebSocket transport comparison (M2) | Planned M2 |
| 🟢 | 🟨 | Per-stage timing (`stt_ms`, `llm_ms`, `tts_ms`, `total_ms`) → OpenTelemetry spans + p50/p95 waterfall (M2) | [pipeline.py](app/pipeline.py), [explainer.html](frontend/explainer.html) |
| 🟢 | ⬜ | VAD & endpointing tuning; barge-in cancel & flush; echo cancellation (M2) | Planned M2 (`echoCancellation: true` enabled in Chrome mic in M1) |
| 🟡 | ⬜ | Semantic turn detection ("I want to book a..." isn't done) | Planned M2 |
| 🟡 | ⬜ | Speculative execution on stable partial transcripts | Planned M2 |
| 🟡 | ⬜ | Pre-warmed connections, filler audio, cached TTS, hedged requests | Planned M2/M6 |
| 🟡 | 🟨 | Audio basics: 16 kHz 16-bit mono PCM & 44-byte WAV framing (M1); jitter/backpressure (M2) | [app.js](frontend/app.js), [speech.py](app/speech.py), [learn.md](learn.md#2-digital-audio-framing-16-khz-mono-pcm--wav) |
| 🟡 | ⬜ | STUN/TURN/ICE and SFU vs P2P | Planned M2 |
| 🟡 | 🟨 | STT `codemix` output style for Hinglish & TTS voice/rate config | [speech.py](app/speech.py) |
| 🔴 | ⬜ | Cascaded vs speech-to-speech models; telephony; diarization | Planned M8 (explain/compare) |

## B. Cost

| Priority | Status | Item | Code / Docs Link |
|---|---|---|---|
| 🟢 | ⬜ | Layered model routing (L0 rules → L1 Laya → L2 Gemini Flash-Lite → L3 SubQ) + Jev optional adapter | Planned M3 |
| 🟡 | ⬜ | Exact + semantic cache; TTS audio cache; prompt caching | Planned M3 |
| 🟡 | 🟨 | Voice-short prompt style (M1; `max_tokens=700` to protect SubQ reasoning + Indic tokenization); summarization, sliding window & strict budgets (M3/M4) | [llm.py](app/llm.py) |
| 🟡 | ⬜ | Per-session/user cost meter & graceful degradation | Planned M3 |
| 🟡 | ⬜ | Unit economics & latency–cost–quality triangle | Planned M3/M8 |
| 🟡 | ⬜ | Experiment: Routing ON vs OFF on same test set | Planned M3 |
| 🔴 | ⬜ | Capacity planning, quantization/on-device models, prompt vs fine-tune vs distill | Planned M8 |

## C. Decisions and Agents

| Priority | Status | Item | Code / Docs Link |
|---|---|---|---|
| 🟢 | ⬜ | Intent detection, confidence thresholds, clarifying questions, structured JSON tool calling | Planned M4 |
| 🟢 | ⬜ | RAG over clinic knowledge base: chunking, embeddings, hybrid search, reranking | Planned M4 |
| 🟢 | 🟨 | Context engineering (voice-first SwasthyaDesk system prompt ordering) | [llm.py](app/llm.py) |
| 🟡 | ⬜ | Agent patterns (LangGraph ReAct, plan-and-execute, supervisor, MCP, LLM gateway) | Planned M4 |
| 🟡 | ⬜ | Conversation state machine (`listening`/`thinking`/`speaking`/`interrupted`) & memory tiers (short-term, summary, long-term vector) | Planned M4 |
| 🟡 | ⬜ | Human nurse handoff path | Planned M4 |
| 🔴 | ⬜ | Speculative decoding, KV cache, continuous batching; parallel tool calls | Planned M8 (explain) |

## D. Guardrails, Security, Privacy

| Priority | Status | Item | Code / Docs Link |
|---|---|---|---|
| 🟢 | ⬜ | Input guardrails (PII redaction, abuse, injection classifier, STT confidence) | Planned M5 |
| 🟢 | 🟨 | Prompt hygiene (`never diagnose` instruction hierarchy M1; spotlighting & canary tokens M5) | [llm.py](app/llm.py) |
| 🟢 | ⬜ | Tool safety (least privilege, allowlists, verbal confirmation) | Planned M5 |
| 🟢 | ⬜ | Output guardrails (moderation, schema check, PII/secret leak filter, "I don't know") | Planned M5 |
| 🟢 | ⬜ | OWASP Top 10 for LLM apps mapped to codebase | Planned M5 |
| 🟢 | ⬜ | Red-team suite `/evals/redteam` (30+ attacks incl. Hinglish & indirect injection) | Planned M5 |
| 🟡 | ✅ | Secrets hygiene: `.env` + `SecretStr` + backend proxy + pre-commit/CI `secret_scan` | [config.py](app/config.py), [main.py](app/main.py), [check_repo.py](scripts/check_repo.py) |
| 🟡 | ⬜ | Indirect injection, JWT auth, rate limiting, DPDP/GDPR consent | Planned M5 |
| 🔴 | ⬜ | Dual-LLM / quarantined-LLM; voice spoofing risk; code sandbox | Planned M5/M8 |

## E. Reliability and Infrastructure

| Priority | Status | Item | Code / Docs Link |
|---|---|---|---|
| 🟢 | 🟨 | Upstream error handling & request timeout (`30s`) + safe `502`/`503` (M1); retries/circuit breakers/fallbacks (M6) | [main.py](app/main.py) |
| 🟡 | ⬜ | SLI/SLO/error budgets, idempotency, async queues, stateless vs stateful | Planned M6 |
| 🟡 | ⬜ | Scaling WebSocket/WebRTC servers (sticky routing, Redis) | Planned M6/M8 |
| 🔴 | ⬜ | Load testing N concurrent callers; multi-region; pub/sub post-call analytics | Planned M8 |

## F. Observability and Evals

| Priority | Status | Item | Code / Docs Link |
|---|---|---|---|
| 🟢 | 🟨 | Stage timing metrics (M1) → OpenTelemetry distributed trace spans + LangSmith (M2/M7) | [pipeline.py](app/pipeline.py) |
| 🟢 | ⬜ | Golden-set evals with prompt regression tests | Planned M7 |
| 🟡 | ⬜ | STT WER, TTS MOS notes, LLM-as-judge bias critique, A/B router flags | Planned M7 |
| 🟡 | ⬜ | Simulated AI callers | Planned M7 |
| 🔴 | ⬜ | Shadow traffic, canary releases, replay testing, drift monitoring | Planned M8 |

## G. Conversation and Product Design

| Priority | Status | Item | Code / Docs Link |
|---|---|---|---|
| 🟢 | ✅ | Voice-first response style (short 2–3 sentences, no markdown, spoken numbers) | [llm.py](app/llm.py) |
| 🟡 | ⬜ | Perceived-latency fillers, disfluency handling ("um", restarts), low-bandwidth UX | Planned M2/M7 |
| 🔴 | ⬜ | Accessibility and offline-first fallbacks | Planned M8 |

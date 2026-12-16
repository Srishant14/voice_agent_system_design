# Resume Bullets, Pitches & Interview Prep (`RESUME_AND_INTERVIEW.md`)

> **Honesty Rule:** Bracketed metrics (`[INSERT MEASURED ...]`) must ONLY be filled with real numbers you personally observed after running `--live` and completing each milestone. Never guess or inflate numbers.

---

## Resume Bullet Drafts (Evolve Across Milestones M1–M8)

1. **End-to-End Voice Pipeline (M1–M2):** Built *SwasthyaDesk*, a bilingual (English/Hindi/Hinglish) real-time voice assistant in Python/FastAPI and Web Audio (`16 kHz` PCM), proxying Gnani STT/TTS and streaming LLM responses with VAD barge-in—cutting Time-to-First-Audio from `[M1 measured serial ms]` to `[M2 measured p50/p95 ms]`.
2. **Cost-Aware Routing & Caching (M3):** Designed an L0–L3 model router (`Router.decide`) combining regex rules, local GPU `Laya` classification (`RTX 4050`), Gemini Flash-Lite, and SubQ Savant (`4M` context), reducing per-minute inference cost by `[M3 Routing ON vs OFF %]` in reproducible evals.
3. **Agentic RAG & Safety Confirmation (M4):** Implemented a LangGraph state machine (`listening`/`thinking`/`speaking`/`interrupted`) with hybrid RAG over clinic test-prep guides and Pydantic-validated appointment tools enforcing explicit verbal confirmation before writes.
4. **LLM Security & Red-Teaming (M5):** Hardened the pipeline against OWASP Top 10 LLM risks using PII redaction, spotlighting, canary tokens, and least-privilege tool allowlists; validated against a 30+ attack multilingual/indirect-injection red-team suite catching `[M5 measured catch rate %]`.
5. **Reliability & Observability (M6–M7):** Added jittered retries, circuit breakers, cross-provider fallback chains, OpenTelemetry-style audio+LLM span tracing, and LangSmith golden-set / WER / simulated-caller regression tests.

---

## Pitches

### 60-Second Pitch (Current M1 + Roadmap Story)
> "I built *SwasthyaDesk*, a bilingual English/Hinglish clinic receptionist and test-prep voice AI assistant designed to teach and demonstrate production AI system design. Instead of wrapping a black-box voice SDK, I implemented the audio pipeline explicitly—Chrome resamples mic input to `16 kHz` mono WAV, proxies it through FastAPI so API keys never touch the browser, transcribes Hinglish via Gnani Prisma STT, reasons via SubQ Savant (`reasoning_effort=low`), and speaks back via Gnani Timbre TTS. Even in Milestone 1, I isolated providers behind `Protocol` interfaces, built automated secret scanning in CI, and added an interactive 3D architecture explainer. Next, in Milestones 2–8, I evolve this baseline into streaming WebSockets with barge-in, GPU-local routing, RAG tools, red-teaming, and load testing."

### 3-Minute Deep-Dive Pitch (M1 Architecture Walkthrough)
Walk through: (1) Why clinic receptionist + test-prep (high stakes for guardrails + Hinglish code-switching + clear ROI), (2) Why `16 kHz` client-side WAV avoids server `ffmpeg` bloat, (3) Why server proxy + `SecretStr` + CI secret scanning protects `X-API-Key-ID`, (4) Why SubQ's `temperature=1` and always-on reasoning motivated `reasoning_effort=low` in M1 and multi-tier routing in M3, (5) How every milestone adds real before/after benchmarks.

---

## 15 Likely Interview Questions (Grounded in This Codebase)

1. **Why not call Gnani and SubQ straight from browser JavaScript to save a network hop?**  
   Browser JS exposes keys in DevTools, and native browser WebSockets cannot attach custom `X-API-Key-ID` headers. Proxying through FastAPI (`app/main.py`) keeps keys inside `SecretStr` (`app/config.py`) and gives us one place for guardrails and cost metering later.
2. **Why does `frontend/app.js` resample audio with `AudioContext` instead of sending `MediaRecorder` WebM?**  
   `MediaRecorder` emits compressed WebM/Opus (`48 kHz`), requiring `ffmpeg` decoding server-side. Resampling to `16 kHz` 16-bit mono WAV (`32 KB/s`) in Web Audio keeps Windows/CI dependencies zero and teaches exact PCM framing.
3. **What is the biggest latency bottleneck in your M1 baseline?**  
   Serial blocking: `VoiceTurnPipeline.run_turn()` in `app/pipeline.py` waits for `100%` of STT, then `100%` of SubQ thinking + generation, then `100%` of TTS before playing audio. M2 pipelines these with streaming + chunking.
4. **What quirk did you discover reading SubQ's docs before writing `app/llm.py`?**  
   `subq-savant-1.4` rejects `temperature != 1` with HTTP `400` and enforces always-on reasoning (`low|high|max`) billed as output tokens—so blindly reusing an OpenAI template at `temperature=0.2` breaks, and leaving reasoning high hurts voice latency.
5. **Why use Python `typing.Protocol` instead of an abstract base class (`ABC`)?**  
   Structural typing in `app/speech.py` and `app/llm.py` lets lightweight test doubles (`FakeSTT`, `FakeLLM` in `tests/test_m1.py`) satisfy contracts without inheritance boilerplate.
6. **Why didn't you use LangGraph in Milestone 1?**  
   M1 is a linear 3-step call (`STT -> LLM -> TTS`). Using LangGraph there adds abstraction without branching value; LangGraph arrives in M3/M4 when conversation state (`listening`/`thinking`/`speaking`/`interrupted`), routing, and tool retries create real graph cycles (documented in `docs/adr/0001`).
7. **How do you prevent empty mic taps from wasting LLM tokens?**  
   `VoiceTurnPipeline.run_turn()` checks `if not stt_result.text:` and returns a short spoken prompt directly via TTS, keeping `llm_ms = 0.0` and `tokens = 0`.
8. **How do you prevent oversized uploads from crashing the server or failing upstream?**  
   `app/main.py` validates `< 44` bytes (missing WAV header -> HTTP `400`) and `> 5 MB` (HTTP `413`), matching Gnani REST STT's 30-second clip constraint.
9. **How do you guarantee API keys never leak into GitHub?**  
   Three layers: `.gitignore` blocks `.env` before `git init`, `Settings` uses Pydantic `SecretStr`, and `scripts/check_repo.py --scan` runs in `.pre-commit-config.yaml` and `.github/workflows/ci.yml`.
10. **How did you make your M1 tests run in CI without spending real API credits?**  
    `tests/test_m1.py` injects deterministic fakes (`FakeSTT`, `FakeLLM`, `FakeTTS`) via `monkeypatch` on `app.main.build_pipeline`, exercising real FastAPI multipart upload, JSON serialization, and `RIFF` WAV verification offline.
11. **Why did you set `output_style="codemix"` on Gnani STT?**  
    Indian patients naturally speak Hinglish (*"fasting blood sugar test ke liye khali pet aana hai?"*), mixing Hindi syntax with English medical terms.
12. **Why enforce spoken-style rules in `SWASTHYA_SYSTEM_PROMPT`?**  
    TTS reads markdown bullets (`*`) and `09:00` awkwardly or literally; instructing 2–3 spoken sentences with spelled-out times (`"nine AM"`) keeps voice UX natural, while setting `max_tokens=700` leaves headroom for SubQ's shared reasoning tokens and Indic scripts without cutting off sentences.
13. **What breaks when testing on a built-in laptop mic without headphones?**  
    Speaker TTS playback bleeds back into the microphone; in M1 Chrome's `echoCancellation: true` helps during push-to-talk, and M2 addresses continuous full-duplex echo + barge-in gating.
14. **How does your M1 design prepare for multi-model routing in M3?**  
    Every LLM sits behind `LLMProvider.generate()`, so adding L0 rules, local `Laya` on the RTX 4050, and Gemini Flash-Lite slots cleanly behind a `Router` without rewriting FastAPI or the frontend.
15. **What would you change first if scaling M1 beyond one laptop?**  
    Replace turn-based REST uploads with persistent WebSockets/WebRTC (M2), move state out of memory into Redis for horizontal workers (M6/M8), and add rate limiting + circuit breakers (M5–M6).

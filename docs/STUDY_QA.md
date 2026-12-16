# System Design Self-Check Q&A (`STUDY_QA.md`)

> Test your understanding of how **SwasthyaDesk** works under the hood. Try answering each question in your own words before expanding or reading the explanation below.

---

## 15 Core System Design Questions (Milestone 1)

1. **Why not call Gnani and SubQ directly from browser JavaScript to save a network hop?**  
   Browser JS exposes keys to anyone opening DevTools, and native browser WebSockets cannot attach custom `X-API-Key-ID` headers. Proxying through FastAPI (`app/main.py`) keeps keys inside `SecretStr` (`app/config.py`) and gives us one place for future guardrails and cost metering.
2. **Why does `frontend/app.js` resample audio with `AudioContext` instead of sending `MediaRecorder` WebM?**  
   `MediaRecorder` emits compressed WebM/Opus (`48 kHz`), requiring server-side `ffmpeg` decoding. Resampling to `16 kHz` 16-bit mono WAV (`32 KB/s`) in Web Audio keeps local setup dependency-free and makes PCM audio framing explicit.
3. **What is the biggest latency bottleneck in Milestone 1?**  
   Serial blocking: `VoiceTurnPipeline.run_turn()` in `app/pipeline.py` waits for `100%` of STT, then `100%` of SubQ thinking + generation, then `100%` of TTS before playing audio (~`13.5 s` total on our live Hinglish test). M2 eliminates this with streaming + chunking.
4. **What API quirk did we discover in SubQ `subq-savant-1.4` before writing `app/llm.py`?**  
   SubQ rejects `temperature != 1` with HTTP `400` and enforces always-on reasoning (`low|high|max`) sharing `max_tokens` with visible output—so blindly reusing `temperature=0.2` fails, and `max_tokens=220` truncated Hindi replies mid-sentence until raised to `700`.
5. **Why use Python `typing.Protocol` instead of an abstract base class (`ABC`)?**  
   Structural typing in `app/speech.py` and `app/llm.py` lets lightweight test doubles (`FakeSTT`, `FakeLLM` in `tests/test_m1.py`) satisfy contracts cleanly without inheritance boilerplate.
6. **Why didn't we put LangGraph inside Milestone 1?**  
   M1 is a linear 3-step call (`STT -> LLM -> TTS`). Using LangGraph there adds abstraction without branching value; LangGraph arrives in M3/M4 when conversation state (`listening`/`thinking`/`speaking`/`interrupted`), routing, and tool retries create real graph cycles (see [ADR 0001](adr/0001-tech-stack-and-simple-layout.md)).
7. **How do we prevent empty mic taps from wasting LLM tokens?**  
   `VoiceTurnPipeline.run_turn()` checks `if not stt_result.text:` and returns a short spoken prompt directly via TTS, keeping `llm_ms = 0.0` and `tokens = 0`.
8. **How do we prevent oversized uploads from crashing the server or failing upstream?**  
   `app/main.py` validates `< 44` bytes (missing WAV header -> HTTP `400`) and `> 5 MB` (HTTP `413`), matching Gnani REST STT's 30-second clip constraint.
9. **How do we guarantee API keys never leak into GitHub?**  
   Three layers: `.gitignore` blocks `.env`, `Settings` uses Pydantic `SecretStr`, and `scripts/check_repo.py --scan` runs in `.pre-commit-config.yaml` and `.github/workflows/ci.yml`.
10. **How can M1 tests run in GitHub Actions without spending real API credits?**  
    `tests/test_m1.py` injects deterministic fakes (`FakeSTT`, `FakeLLM`, `FakeTTS`) via `monkeypatch` on `app.main.build_pipeline`, exercising real FastAPI multipart upload, JSON serialization, and `RIFF` WAV verification offline.
11. **Why set `output_style="codemix"` on Gnani STT?**  
    Indian callers naturally speak Hinglish (*"fasting blood sugar test ke liye khali pet aana hai?"*), mixing Hindi syntax with English medical terms.
12. **Why enforce spoken-style rules in `SWASTHYA_SYSTEM_PROMPT`?**  
    TTS reads markdown bullets (`*`) and `09:00` awkwardly; instructing 2–3 spoken sentences with spelled-out times (`"nine AM"`) keeps voice UX natural, while `max_tokens=700` protects Indic + reasoning tokens from truncation.
13. **What breaks when testing on a built-in laptop mic without headphones?**  
    Speaker TTS playback bleeds back into the microphone; Chrome's `echoCancellation: true` helps during push-to-talk in M1, and M2 adds continuous full-duplex echo gating and barge-in cancellation.
14. **Why did our 3D/2D explainer initially animate too fast on gaming laptops?**  
    `requestAnimationFrame` stepped by a fixed amount per frame, running 2.4x faster on 144 Hz screens than 60 Hz screens. Normalizing with clamped `deltaTime` (`0..0.05 s`) makes motion calm and identical at every refresh rate.
15. **How does M1's architecture stay reusable as we grow into M2–M8?**  
    `Settings.require_secret()` and `build_default_pipeline()` live outside FastAPI so CLI benchmarks, tests, and future WebSocket/LangGraph stages reuse the exact same provider wiring.

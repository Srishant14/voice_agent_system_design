# SwasthyaDesk System Design Learning Book (`learn.md`)

> **Welcome!** This is your plain-English textbook built directly around the code in this repo.  
> Every concept is grounded in files you can open and run today.

---

## Read This First (Easy → Advanced Path)

| Stage | Read & Run Order | What You Will Master |
|---|---|---|
| **1. Beginner Core (M1 — Here Now)** | 1. Glossary below<br>2. [app/config.py](app/config.py)<br>3. [app/speech.py](app/speech.py) & [app/llm.py](app/llm.py)<br>4. [app/pipeline.py](app/pipeline.py) & [app/main.py](app/main.py)<br>5. [frontend/app.js](frontend/app.js) | Secret hygiene, 16 kHz PCM/WAV audio, backend proxy boundary, `Protocol` adapters, SubQ reasoning trade-offs, serial latency baseline |
| **2. Real-Time Streaming (M2)** | Coming next | WebSockets vs WebRTC, VAD/barge-in, sentence chunking, OpenTelemetry spans & TTFA |
| **3. Cost & Routing (M3)** | Planned | L0 rules, local Laya GPU classifier (RTX 4050), Gemini Flash-Lite vs SubQ Savant, caching |
| **4. Agents, Tools & RAG (M4)** | Planned | LangGraph state machine, hybrid search + rerank, confirmation gates |
| **5. Security & Guardrails (M5)** | Planned | PII redaction, spotlighting, canary tokens, OWASP Top 10, 30+ red-team attacks |
| **6–8. Scale & Evals (M6–M8)** | Planned | Circuit breakers, LangSmith evals, WER, load testing, unit economics |

---

## Glossary (Terms Defined on First Appearance)

- **STT (Speech-to-Text):** Model that turns audio waves into written words (here: Gnani `prisma-v3.0`).
- **TTS (Text-to-Speech):** Model that turns written words into spoken audio (here: Gnani `timbre-v3.0`).
- **Turn-Based / Synchronous Pipeline:** Each stage finishes 100% before the next stage starts (`STT` finishes → `LLM` starts → `LLM` finishes → `TTS` starts).
- **TTFA (Time-to-First-Audio):** Time from when the user stops speaking until the first audio byte plays back. In M1, `TTFA ≈ Total Turn Time`.
- **PCM / WAV (`16 kHz`, `16-bit`, `mono`):** Uncompressed digital audio measuring sound amplitude 16,000 times per second using 2 bytes (`-32768` to `32767`) per sample, wrapped with a 44-byte RIFF/WAVE header.
- **Trust Boundary:** The line separating untrusted client browsers (where users can inspect all code/network traffic) from your trusted server (where `.env` API keys live).
- **Protocol (Dependency Inversion):** A Python structural interface (`typing.Protocol`) defining *what* methods a provider has (`generate`, `transcribe`, `synthesize`) without locking code to one vendor.
- **Reasoning Tokens:** Internal "thinking" tokens models like `subq-savant-1.4` generate before producing the spoken answer; they improve accuracy on complex tasks but add latency and output token cost.

---

## Framework vs. Hand-Written Notes (Milestone 1)

| Library Used in M1 | What It Does for Us | What the Hand-Written Equivalent Looks Like |
|---|---|---|
| **FastAPI (`app/main.py`)** | Parses multipart WAV uploads (`UploadFile`), validates inputs, generates `/docs`, runs async handlers | Writing raw `asyncio` TCP/HTTP socket parsing or standard `http.server` with manual `multipart` boundary splitting |
| **Pydantic Settings (`app/config.py`)** | Loads `.env`, validates types, masks `SecretStr` in logs | Manually calling `python-dotenv` + `os.environ.get()` + custom `__repr__` masking in every module |
| **OpenAI SDK (`app/llm.py`)** | Builds JSON requests, pools connections, parses `choices[0].message.content` and `usage` | Calling `httpx.AsyncClient.post("https://api.subq.ai/v1/chat/completions", json=...)` directly (we kept `httpx` raw for Gnani in `app/speech.py` so you see both!) |

*(LangGraph and LangChain enter in **M3/M4** once branching conversation states, routers, and tool loops justify them; see [ADR 0001](docs/adr/0001-tech-stack-and-simple-layout.md).)*

---

## Concept 1: The Synchronous Voice Loop vs. Streaming

### What It Is (Plain English + Analogy)
Think of a **3-runner relay race**: Runner 1 (Gnani STT) runs the whole track, stops, and hands the baton to Runner 2 (SubQ LLM), who runs the whole track and hands the baton to Runner 3 (Gnani TTS). Only then does the user hear sound.

### Problem It Solves
Before adding streaming concurrency, you need a clean, deterministic **baseline** where you can isolate whether latency comes from STT, LLM thinking, or TTS synthesis.
- **Measured in M1:**
  - Automated FastAPI smoke test (`test_voice_turn_smoke_e2e`) passes offline in CI.
  - **Live `.env` measurement (`scripts/check_repo.py --live`):** SubQ Savant (`reasoning_effort=low`) = `4,706.4 ms`, Gnani Timbre TTS = `1,627.0 ms`, Gnani Prisma STT = `807.7 ms` (**Total M1 Serial Baseline = `7,141.1 ms` / ~7.14 s**). Notice how SubQ alone is ~66% of turn latency!

### How It Is Implemented Here
- Orchestrator: `VoiceTurnPipeline.run_turn()` in [app/pipeline.py](app/pipeline.py)
- HTTP endpoint: `voice_turn()` in [app/main.py](app/main.py)

### Trade-offs & Alternatives Rejected
- **Alternative rejected:** Jumping straight to bidirectional WebSockets + WebRTC + barge-in on day one. That mixes audio buffering bugs with API auth bugs, making debugging miserable for beginners.
- **Trade-off:** Total delay equals `stt_ms + llm_ms + tts_ms` (typically several seconds in live speech APIs), which we fix in M2.

### Failure Modes / What Breaks
1. **Empty mic capture** (user taps button for 0.1s) → guarded in `app/pipeline.py` by returning a polite fallback without paying for an LLM call.
2. **Oversized upload (> 5 MB)** → rejected with HTTP `413` in `app/main.py` before hitting Gnani's 30s REST limit.

### Reuse Checklist
- [ ] Measure `time.perf_counter()` per stage, never only total request time.
- [ ] Short-circuit empty STT transcripts before calling the LLM.
- [ ] Enforce max upload size at the edge (`413`).

### Try This (3 Experiments)
1. Open `http://localhost:8000/explainer` and drag the `SubQ LLM` slider from `500 ms` to `2500 ms` to see why serial waiting dominates M1 latency.
2. Change `SUBQ_REASONING_EFFORT` in `.env` from `low` to `high` and compare `llm_ms` in the Chrome UI waterfall!
3. Tap "Hold to Speak" briefly in silence and verify `llm_ms` stays `0.0 ms` in the response metrics.

### Quiz (With Answers)
1. **Q:** Why does M1 wait for `STT + LLM + TTS` instead of overlapping them?  
   **A:** REST STT needs the full clip, non-streaming LLM generates the full answer before TTS starts, and REST TTS synthesizes the entire WAV before playback.
2. **Q:** Why not skip the empty-transcript check in `run_turn()`?  
   **A:** Sending blank text to an LLM wastes tokens, adds latency, and causes unpredictable hallucinated replies.
3. **Q:** What happens if someone uploads a 50 MB audio file?  
   **A:** `app/main.py` rejects it with HTTP `413` before exhausting memory or failing Gnani's 30-second REST clip limit.

> **If you only know basic Python:**
> ```python
> text = stt.transcribe(wav_bytes)   # 1. Ear
> reply = llm.generate(text)         # 2. Brain
> audio = tts.synthesize(reply)      # 3. Mouth
> ```
> *Prerequisites:* Python functions, `async/await` basics ([Real Python Async IO](https://realpython.com/async-io-python/)).

> **Explain It Out Loud (2–3 Sentences):**  
> "In Milestone 1, I deliberately built a synchronous `STT -> LLM -> TTS` baseline with per-stage `perf_counter` instrumentation so I could measure exact stage bottlenecks before adding complexity. That proved how much time serial waiting—especially LLM reasoning latency—adds to Time-to-First-Audio, setting up a clean before/after benchmark for M2 streaming."

---

## Concept 2: Digital Audio Framing (`16 kHz` Mono PCM & WAV)

### What It Is (Plain English + Analogy)
Sound is a continuous air pressure wave. A microphone chops that wave into snapshots **16,000 times per second** (`16 kHz`), stores each snapshot as a 16-bit integer (`-32768..32767`), and adds a **44-byte shipping label** (`RIFF/WAVE` header) at the front so any player or STT engine knows the speed and shape of the bytes.

### Problem It Solves
Chrome's `MediaRecorder` outputs compressed `WebM/Opus` containers at `48 kHz` by default. Many speech engines or WebSocket pipelines expect raw `16 kHz` 16-bit mono PCM/WAV. Resampling explicitly in Web Audio eliminates mystery codec mismatches.

### How It Is Implemented Here
- Browser downsampler + WAV builder: `downsampleTo16k()` and `encodeWav16kMono()` in [frontend/app.js](frontend/app.js)
- Python WAV encoder: `encode_pcm16_to_wav()` in [app/speech.py](app/speech.py)

### Trade-offs & Alternatives Rejected
- **Alternative rejected:** Uploading `WebM/Opus` and shelling out to `ffmpeg` server-side on every turn. Adding `ffmpeg` binary dependencies breaks easy Windows setup and adds transcoding latency.

### Failure Modes / What Breaks
- **Wrong sample rate in WAV header** (e.g., packing `48 kHz` samples but writing `16000` in header) → audio plays 3x slower like a deep monster voice, destroying STT accuracy!
- **Sending empty `< 44` bytes** → rejected cleanly with HTTP `400` in [app/main.py](app/main.py).

### Reuse Checklist
- [ ] Standardize internal STT audio to `16 kHz`, `16-bit` signed little-endian, `1` channel (mono) = `32,000 bytes/sec`.
- [ ] Validate minimum `44`-byte WAV length at the API edge.

### Try This (3 Experiments)
1. Check `test_wav_header_encoder` in [tests/test_m1.py](tests/test_m1.py) and calculate the byte size of 2 seconds of `16 kHz` 16-bit mono audio (`44 + 2 * 16000 * 2 = 64,044` bytes).
2. In Chrome DevTools Network tab, inspect the `mic.wav` multipart upload size after speaking for 3 seconds (~96 KB!).
3. Try speaking Hinglish (`"Mera CBC report kab aayega?"`) with `indic-auto` vs `hi-IN` vs `en-IN` and compare `transcript`.

### Quiz (With Answers)
1. **Q:** How many bytes per second is `16 kHz` 16-bit mono PCM?  
   **A:** `16,000 samples/s * 2 bytes/sample * 1 channel = 32,000 bytes/s` (~31.25 KB/s).
2. **Q:** Why do we enable `echoCancellation: true` in Chrome's `getUserMedia`?  
   **A:** On a laptop with built-in speakers + mic, it suppresses the assistant's own voice from feeding back into the mic.
3. **Q:** Why use `AudioContext` resampling in JS instead of `ffmpeg` on Windows?  
   **A:** Zero external OS binary installs and zero server transcoding delay.

> **If you only know basic Python:**
> ```python
> bytes_per_sec = 16000 * 2 * 1  # sample_rate * 2_bytes (16-bit) * mono
> header = b"RIFF" + ...         # 44-byte WAV label
> wav_bytes = header + raw_pcm
> ```
> *Prerequisites:* Python `bytes` and `struct.pack` ([Python struct docs](https://docs.python.org/3/library/struct.html)).

> **Explain It Out Loud (2–3 Sentences):**  
> "Instead of shipping compressed browser WebM/Opus and spawning `ffmpeg` on the backend, I resampled mic audio client-side in Web Audio directly to `16 kHz` 16-bit mono WAV (`32 KB/s`). That keeps deployment dependency-free on Windows and guarantees predictable PCM geometry for streaming STT in M2."

---

## Concept 3: Backend Proxy Boundary & Secret Hygiene

### What It Is (Plain English + Analogy)
Never hand your house keys to every guest just so they can knock on the fridge. Keep API keys (`GNANI_API_KEY`, `SUBQ_API_KEY`) locked inside the server's `.env`, and let the browser talk only to your FastAPI endpoint.

### Problem It Solves
1. Anyone can steal keys embedded in browser JavaScript.
2. Gnani uses a custom `X-API-Key-ID` header that native browser WebSockets cannot even send during handshakes.
3. Accidental git commits of keys leak credentials permanently in git history.

### How It Is Implemented Here
- Secret loading & masking: `Settings` with `SecretStr` in [app/config.py](app/config.py)
- Backend proxy: `build_pipeline()` and `voice_turn()` in [app/main.py](app/main.py)
- Automated secret guard: `scan_for_secrets()` in [scripts/check_repo.py](scripts/check_repo.py) + [.pre-commit-config.yaml](.pre-commit-config.yaml) + [.github/workflows/ci.yml](.github/workflows/ci.yml)

### Trade-offs & Alternatives Rejected
- **Alternative rejected:** Ephemeral client tokens. Adds extra token-minting infrastructure before we even verify the core pipeline; backend proxy also sets us up cleanly for M5 guardrails and M3 cost metering!

### Failure Modes / What Breaks
- Calling `repr(settings)` or logging exceptions could leak plaintext keys if plain `str` were used—solved via Pydantic `SecretStr`.
- Missing `.env` keys fail with clean HTTP `503` (never `500` stack trace leaking internals).

### Reuse Checklist
- [ ] Add `.env` to `.gitignore` **before** `git init` / first commit.
- [ ] Wrap secrets in Pydantic `SecretStr`.
- [ ] Run regex secret scanning in pre-commit AND CI.

### Try This (3 Experiments)
1. Run `uv run python scripts/check_repo.py --scan` to test the scanner locally.
2. Look at `test_settings_masks_secrets` in [tests/test_m1.py](tests/test_m1.py) to verify `SecretStr` hides keys in `repr()`.
3. Hit `http://localhost:8000/api/v1/capabilities` to see what safe metadata the frontend gets instead of keys.

### Quiz (With Answers)
1. **Q:** Why can't Chrome call `wss://api.vachana.ai` directly?  
   **A:** Two reasons: it would expose `GNANI_API_KEY` to anyone opening DevTools, and browser WebSockets cannot set custom `X-API-Key-ID` headers.
2. **Q:** If `.env` is in `.gitignore`, why still add `scripts/check_repo.py --scan`?  
   **A:** Defense in depth: developers sometimes temporarily hardcode a key in a test or script and commit it by mistake.
3. **Q:** What should you do if an API key is ever pasted into chat?  
   **A:** Treat it as compromised immediately, rotate/revoke it in the provider console, and put the new key only in local `.env`.

> **If you only know basic Python:**
> ```python
> from pydantic import SecretStr
> key = SecretStr("real-secret")
> print(key)  # prints '**********', never the real key!
> ```
> *Prerequisites:* Environment variables and `.gitignore` ([12-Factor Config](https://12factor.net/config)).

> **Explain It Out Loud (2–3 Sentences):**  
> "I enforced a strict server trust boundary where Chrome communicates solely with FastAPI, keeping `GNANI_API_KEY` and `SUBQ_API_KEY` inside Pydantic `SecretStr` settings loaded from `.env`. We backed this with `.gitignore`, pre-commit hooks, and a CI regex secret scanner so credentials can never leak to the client or GitHub."

---

## Concept 4: `Protocol` Adapters & SubQ API Realities

### What It Is (Plain English + Analogy)
Like a universal **3-pin wall socket**: your house wiring (`VoiceTurnPipeline`) only cares about the socket shape (`STTProvider`, `LLMProvider`, `TTSProvider`), so in Milestone 3 we can plug in Gemini or local Laya without rewriting the pipeline.

### Problem It Solves
Prevents vendor lock-in AND isolates vendor quirks! For example, SubQ's `subq-savant-1.4` throws HTTP `400` if `temperature != 1` or if reasoning is disabled, and its always-on reasoning adds thinking latency unless `reasoning_effort="low"` and `max_tokens` are carefully controlled.

### How It Is Implemented Here
- Protocols & Gnani adapters: `STTProvider`, `TTSProvider`, `GnaniSTT`, `GnaniTTS` in [app/speech.py](app/speech.py)
- LLM Protocol & SubQ adapter: `LLMProvider`, `SubQLLM` in [app/llm.py](app/llm.py)

### Trade-offs & Alternatives Rejected
- **Alternative rejected:** Using a generic `ChatOpenAI(temperature=0.2)` wrapper blindly in M1. That would fail with `400 unsupported_value` on SubQ and hide why SubQ behaves differently from standard OpenAI models!

### Failure Modes / What Breaks
- Passing `temperature=0.0` to `subq-savant-1.4` → `400` error (pinned cleanly to `1` in `SubQLLM.build_request_kwargs`).
- **Low `max_tokens` cutting off Hindi / Indic replies mid-sentence:** SubQ shares `max_tokens` across BOTH internal reasoning tokens and visible spoken tokens, AND non-English Devanagari/Indic words split into ~2–3x more BPE tokens than English. Setting `max_tokens=220` initially chopped off non-English replies mid-sentence; raising `max_tokens=700` in M1 while relying on `SWASTHYA_SYSTEM_PROMPT` ("2 to 3 short sentences") prevents truncated sentences (strict token budgets & summarization arrive in M3/M4).
- Long markdown answers from LLM → Gnani TTS literally reads asterisks and bullet symbols out loud; mitigated by `SWASTHYA_SYSTEM_PROMPT`.

### Reuse Checklist
- [ ] Define `typing.Protocol` interfaces before writing vendor SDK calls.
- [ ] Read provider docs for parameter constraints before assuming "OpenAI-compatible" means identical.
- [ ] Give reasoning models + multilingual Indic scripts enough `max_tokens` headroom so thinking tokens don't cut off spoken replies.

### Try This (3 Experiments)
1. Inspect `test_subq_payload_respects_api_constraints` in [tests/test_m1.py](tests/test_m1.py).
2. Notice how `FakeSTT`, `FakeLLM`, and `FakeTTS` in `tests/test_m1.py` don't inherit from any base class—Python `Protocol` structural typing accepts them automatically!
3. Read `SWASTHYA_SYSTEM_PROMPT` in [app/llm.py](app/llm.py) and notice why `"09:00"` is forbidden in voice answers.

### Quiz (With Answers)
1. **Q:** How does Python `Protocol` differ from ABC inheritance?  
   **A:** `Protocol` uses structural typing ("duck typing with type checks"): any class with matching method signatures satisfies the contract without importing or subclassing a parent class.
2. **Q:** Why pass `reasoning_effort="low"` and `max_tokens=700` (not `220`) to SubQ in a multilingual voice app?  
   **A:** SubQ Savant shares `max_tokens` between internal thinking tokens and final speech tokens, and Hindi/Indic scripts require 2–3x more tokens per word; `700` prevents mid-sentence cut-offs while prompt rules keep speech short.
3. **Q:** Why keep `output_style="codemix"` in `GnaniSTT`?  
   **A:** Indian callers naturally mix Hindi grammar with English medical terms (`"fasting sugar test"`), and `codemix` preserves that smoothly.

> **If you only know basic Python:**
> ```python
> class LLMProvider(Protocol):
>     async def generate(self, text: str) -> str: ...
> # Any class with `async def generate(...)` plugs right in!
> ```
> *Prerequisites:* Python classes and type hints ([PEP 544 Protocols](https://peps.python.org/pep-0544/)).

> **Explain It Out Loud (2–3 Sentences):**  
> "I decoupled speech and LLM integrations behind minimal `typing.Protocol` contracts so the orchestrator stays vendor-agnostic and trivial to unit-test with deterministic doubles. Reading SubQ's API constraints early—and discovering how shared reasoning tokens plus Indic BPE tokenization ate up a tight `max_tokens=220` budget—let us size `max_tokens=700` cleanly without truncating Hindi answers."

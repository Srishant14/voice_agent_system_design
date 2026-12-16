# ADR 0001: Tech Stack, Minimal M1 Layout, and Vanilla Chrome Frontend

- **Status:** Accepted (Milestone 1)
- **Date:** 2026-12-16

## Context

This repository is designed as an open AI system design learning resource for:
1. Students learning production AI systems engineering from first principles.
2. Beginners cloning the repo who know basic Python and small LangGraph workflows.
3. Contributors studying clean architectural boundaries and engineering trade-offs.

A heavy microservices layout or a React/Vite/TypeScript build chain in Milestone 1 would hide audio framing and network boundaries behind tooling boilerplate.

## Decision

1. **Python 3.13 pinned via `uv` (`>=3.11`):** Even though default Windows `python` was `3.10.10`, `uv python pin 3.13` gives every learner identical environments with zero manual installer friction and **no Docker dependency**.
2. **Five-module M1 backend (`app/`):** `config.py`, `speech.py`, `llm.py`, `pipeline.py`, `main.py`—each under ~150 lines, using `typing.Protocol` interfaces so we get Dependency Inversion without premature 20-file enterprise sprawl.
3. **Vanilla HTML/JS + Web Audio (`frontend/`):** Instead of Vite/React, Chrome captures mic input via `AudioContext`, resamples to `16 kHz` 16-bit mono WAV in ~40 readable lines (`frontend/app.js`), and serves an interactive Three.js 3D explorer (`frontend/explainer.html`) directly from FastAPI.
4. **Defer LangGraph/LangChain wrappers until M3/M4:** M1 is a 3-step linear relay (`STT -> LLM -> TTS`); wrapping a linear 3-call sequence in LangGraph would add framework noise without teaching value. LangGraph enters cleanly in M3/M4 when branching state (`listening`/`thinking`/`speaking`/`interrupted`), routing, and tool loops actually demand a state graph.

## Consequences

- **Positive:** Beginners can read the entire M1 backend in 15 minutes and run it in 3 commands.
- **Trade-off:** As M2–M6 add streaming, routing, RAG, and guardrails, we will split focused modules (`app/routing/`, `app/rag/`, `app/guardrails/`) one milestone at a time while keeping M1's `Protocol` contracts intact.

# Learning & Contributing Guide

Welcome! **SwasthyaDesk** is designed so someone with basic Python (and maybe a little LangChain/LangGraph familiarity) can clone it, run a real voice AI assistant locally, and follow how every production AI concept is built step by step.

## How to Study This Repo Milestone-by-Milestone

Every milestone has a Git tag (`m1-basic-voice-loop`, `m2-...`) and a guide in `docs/milestones/`:

```powershell
# Check out Milestone 1 exactly as it stood when finished:
git checkout m1-basic-voice-loop
```

Recommended reading order for M1:
1. [README.md](README.md) — Big picture and 5-minute setup.
2. [docs/milestones/M1/README.md](docs/milestones/M1/README.md) — Goal, step-by-step commands, and real numbers.
3. [learn.md](learn.md) — Concept explanations, 3-line Python summaries, and self-check quizzes.
4. `app/config.py` → `app/speech.py` → `app/llm.py` → `app/pipeline.py` → `app/main.py`.
5. `frontend/app.js` and `frontend/explainer.html` (`http://localhost:8000/explainer`).

## Security Rules (Non-Negotiable)

- **Never** commit `.env`, `.wav`/`.pcm` personal recordings, or real API keys.
- Run before every commit:
  ```powershell
  uv run python scripts/check_repo.py --scan
  uv run ruff check .
  uv run pytest
  ```
- Install local git pre-commit hooks once:
  ```powershell
  uv run pre-commit install
  ```

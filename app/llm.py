"""LLM protocol and SubQ (`api.subq.ai/v1`) adapter for Milestone 1.

WHY SUBQ-ONLY IN MILESTONE 1:
Keeping one stateless LLM provider lets learners master the voice loop first
without multi-model routing or memory state noise. In Milestone 3 we add our
L0–L3 router + Gemini Flash-Lite; in Milestone 4 we add conversation memory.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from openai import AsyncOpenAI

# Voice-first system prompt: short sentences, zero markdown bullets, spoken numbers,
# and strict clinic safety boundaries ("never diagnose or prescribe").
SWASTHYA_SYSTEM_PROMPT = """You are SwasthyaDesk, a warm, polite clinic receptionist and test-prep \
voice assistant.
Follow these strict voice-first rules:
1. Reply in 2 to 3 short, natural spoken sentences (no markdown, no bullets, no emojis).
2. Match the user's language style naturally (English, Hindi, or Hinglish).
3. Write numbers as words (say "nine AM" instead of "09:00", "ten hours" instead of "10 hrs").
4. Clinic timings: Monday to Saturday, eight AM to eight PM. Fasting blood sugar needs eight \
to twelve hours fasting; CBC and HbA1c need no fasting.
5. SAFETY: Never diagnose diseases or prescribe medicines. For medical diagnosis or urgent \
symptoms, clearly say you cannot diagnose and recommend speaking to a doctor or emergency care.
"""


@dataclass(slots=True)
class LLMReply:
    """Structured reply plus token metadata returned by an LLM adapter."""

    text: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0


class LLMProvider(Protocol):
    """Contract every LLM adapter must satisfy."""

    async def generate(self, user_text: str, language_hint: str) -> LLMReply: ...


class SubQLLM:
    """SubQ Savant adapter (`https://api.subq.ai/v1`) using the OpenAI SDK.

    KEY SUBQ DOCS QUIRKS HANDLED HERE:
    1. `temperature` MUST be `1` (or omitted) — passing `0.2` throws HTTP 400.
    2. `subq-savant-1.4` has always-on reasoning (`low` | `high` | `max`).
       `max_tokens` covers BOTH internal reasoning tokens AND visible output
       tokens, and non-English / Devanagari scripts take ~2-3x more tokens per
       word than English. So we set `max_tokens=700` to avoid mid-sentence
       cut-offs while relying on the system prompt to keep spoken answers brief.
    """

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.subq.ai/v1",
        model: str = "subq-savant-1.4",
        reasoning_effort: str = "low",
        max_tokens: int = 700,
        timeout_s: float = 30.0,
    ) -> None:
        self.model = model
        self.reasoning_effort = reasoning_effort
        self.max_tokens = max_tokens
        self._client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url.rstrip("/"),
            timeout=timeout_s,
        )

    def build_request_kwargs(self, user_text: str, language_hint: str) -> dict[str, object]:
        """Build the exact SubQ Chat Completions payload (kept public for unit tests)."""
        return {
            "model": self.model,
            "temperature": 1,  # Required by SubQ Savant (fixed at 1).
            "reasoning_effort": self.reasoning_effort,
            "max_tokens": self.max_tokens,
            "messages": [
                {"role": "system", "content": SWASTHYA_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"[Preferred speech locale: {language_hint}]\n{user_text}",
                },
            ],
        }

    async def generate(self, user_text: str, language_hint: str) -> LLMReply:
        """Run one stateless chat completion against SubQ and return spoken text."""
        kwargs = self.build_request_kwargs(user_text, language_hint)
        response = await self._client.chat.completions.create(**kwargs)  # type: ignore[arg-type]

        text = (response.choices[0].message.content or "").strip()
        usage = getattr(response, "usage", None)
        return LLMReply(
            text=text or "Sorry, I did not catch that clearly. Could you please repeat?",
            model=self.model,
            input_tokens=int(getattr(usage, "prompt_tokens", 0) or 0),
            output_tokens=int(getattr(usage, "completion_tokens", 0) or 0),
        )

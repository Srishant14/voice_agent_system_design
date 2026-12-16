"""Repository secret scanner (`--scan`) and live `.env` end-to-end probe (`--live`).

WHY THIS SINGLE SCRIPT EXISTS:
1. `--scan` runs in pre-commit and GitHub Actions CI to prevent any API key from
   ever reaching GitHub.
2. `--live` reuses `build_default_pipeline()` directly from `app.pipeline` to
   measure real step-by-step latency (`STT`, `SubQ LLM`, `TTS`, `Total`) from `.env`.
"""

from __future__ import annotations

import argparse
import asyncio
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Gnani API key", re.compile(r"vach_[A-Za-z0-9_]{20,}")),
    ("SubQ/OpenAI-style key", re.compile(r"sk-proj-[A-Za-z0-9_-]{16,}")),
    ("Google AI Studio key", re.compile(r"AIza[0-9A-Za-z_-]{25,}")),
    ("Google OAuth/API token", re.compile(r"AQ\.[A-Za-z0-9_-]{20,}")),
    ("LangSmith key", re.compile(r"lsv2_(?:pt|sk)_[A-Za-z0-9_]{20,}")),
]

SCAN_SKIP_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache", "node_modules"}


def iter_candidate_files() -> list[Path]:
    """List git-tracked/non-ignored files (skipping `.env`) for secret scanning."""
    try:
        out = subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
            cwd=ROOT,
            text=True,
        )
        return [ROOT / line.strip() for line in out.splitlines() if line.strip()]
    except Exception:
        files: list[Path] = []
        for path in ROOT.rglob("*"):
            if any(part in SCAN_SKIP_DIRS for part in path.parts):
                continue
            if path.is_file() and path.name != ".env":
                files.append(path)
        return files


def scan_for_secrets(files: list[Path] | None = None) -> list[str]:
    """Return human-readable findings if any file contains a real-looking secret."""
    findings: list[str] = []
    for path in files if files is not None else iter_candidate_files():
        if not path.is_file() or path.name == ".env":
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            for label, pattern in SECRET_PATTERNS:
                if pattern.search(line):
                    rel = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
                    findings.append(f"{rel}:{lineno}: potential {label} detected")
    return findings


async def probe_live_providers() -> int:
    """Run an end-to-end M1 turn using our reusable pipeline and print stage latency."""
    sys.path.insert(0, str(ROOT))
    from app.config import MissingSecretError, get_settings
    from app.pipeline import build_default_pipeline

    try:
        pipeline = build_default_pipeline(get_settings())
    except MissingSecretError as exc:
        print(f"Missing `.env` key: {exc}")
        return 1

    sample_path = ROOT / "sample_data" / "hinglish_fasting_query.wav"
    if sample_path.exists():
        wav_bytes = sample_path.read_bytes()
    else:
        synth = await pipeline.tts.synthesize(
            "Kal fasting blood sugar test ke liye khali pet aana hai kya?",
            language_code="hi-IN",
        )
        sample_path.parent.mkdir(parents=True, exist_ok=True)
        sample_path.write_bytes(synth.audio_bytes)
        wav_bytes = synth.audio_bytes

    result = await pipeline.run_turn(wav_bytes, language_code="indic-auto")
    m = result.metrics
    print("=== SwasthyaDesk M1 End-to-End Live Latency Benchmark ===")
    print(f"Transcript ({result.detected_language}): {result.transcript!r}")
    print(f"Reply ({m.llm_model}): {result.reply_text!r}")
    print(f"  1. Gnani STT  : {m.stt_ms:8.1f} ms")
    print(f"  2. SubQ LLM   : {m.llm_ms:8.1f} ms  (in={m.input_tokens}, out={m.output_tokens})")
    print(f"  3. Gnani TTS  : {m.tts_ms:8.1f} ms  (b64={len(result.audio_base64)} chars)")
    print(f"  TOTAL TURN    : {m.total_ms:8.1f} ms")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Repo security scan & live M1 provider probe")
    parser.add_argument("--scan", action="store_true", help="Scan tracked files for leaked keys")
    parser.add_argument("--live", action="store_true", help="Benchmark M1 E2E turn via .env")
    args = parser.parse_args()

    if not args.scan and not args.live:
        args.scan = True

    if args.scan:
        findings = scan_for_secrets()
        if findings:
            print("SECRET SCAN FAILED:")
            for item in findings:
                print(f"  - {item}")
            return 1
        print("Secret scan passed: 0 potential secrets found.")

    if args.live:
        return asyncio.run(probe_live_providers())

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

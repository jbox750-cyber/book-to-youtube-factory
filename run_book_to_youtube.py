#!/usr/bin/env python3
"""Simple end-to-end book-to-video pipeline.

Flow:
1) Ensure /input/book.txt exists.
2) Convert text to speech with OpenAI if OPENAI_API_KEY is set.
3) If TTS fails, generate dummy silent audio.
4) Render a basic video with ffmpeg.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

INPUT_DIR = Path("/input")
OUTPUT_DIR = Path("/output")
BOOK_PATH = INPUT_DIR / "book.txt"
AUDIO_PATH = OUTPUT_DIR / "narration.wav"
VIDEO_PATH = OUTPUT_DIR / "book_video.mp4"

EXAMPLE_TEXT = (
    "Chapter 1\n"
    "This is example text generated because /input/book.txt was missing. "
    "Replace this file with your own book content and run again."
)


def log(msg: str) -> None:
    print(f"[book-to-youtube] {msg}")


def ensure_book_file() -> str:
    """Create /input/book.txt if missing and return its text."""
    try:
        INPUT_DIR.mkdir(parents=True, exist_ok=True)
    except Exception as exc:
        raise RuntimeError(f"Could not create input directory '{INPUT_DIR}': {exc}") from exc

    if not BOOK_PATH.exists():
        BOOK_PATH.write_text(EXAMPLE_TEXT, encoding="utf-8")
        log(f"Created missing book file: {BOOK_PATH}")

    try:
        text = BOOK_PATH.read_text(encoding="utf-8").strip()
    except Exception as exc:
        raise RuntimeError(f"Could not read '{BOOK_PATH}': {exc}") from exc

    if not text:
        raise RuntimeError(
            f"'{BOOK_PATH}' is empty. Add text to this file and run again."
        )

    return text


def require_ffmpeg() -> str:
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError(
            "ffmpeg is not installed or not on PATH. "
            "Install ffmpeg first, then rerun this script."
        )
    return ffmpeg_bin


def run_cmd(cmd: list[str], error_context: str) -> None:
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:
        stderr = exc.stderr.strip() if exc.stderr else "(no stderr)"
        stdout = exc.stdout.strip() if exc.stdout else "(no stdout)"
        raise RuntimeError(
            f"{error_context}\nCommand: {' '.join(cmd)}\nstdout: {stdout}\nstderr: {stderr}"
        ) from exc


def tts_with_openai(text: str) -> bool:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        log("OPENAI_API_KEY not set. Using dummy audio fallback.")
        return False

    try:
        from openai import OpenAI
    except Exception as exc:
        log(f"OpenAI SDK not available ({exc}). Using dummy audio fallback.")
        return False

    try:
        client = OpenAI(api_key=api_key)
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        spoken_text = text[:4000]
        with client.audio.speech.with_streaming_response.create(
            model="gpt-4o-mini-tts",
            voice="alloy",
            input=spoken_text,
            format="wav",
        ) as response:
            response.stream_to_file(AUDIO_PATH)

        log(f"OpenAI TTS audio created: {AUDIO_PATH}")
        return True
    except Exception as exc:
        log(f"OpenAI TTS failed: {exc}. Using dummy audio fallback.")
        return False


def create_dummy_audio(ffmpeg_bin: str, seconds: int = 30) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg_bin,
        "-y",
        "-f",
        "lavfi",
        "-i",
        "anullsrc=r=44100:cl=stereo",
        "-t",
        str(seconds),
        str(AUDIO_PATH),
    ]
    run_cmd(cmd, "Failed to generate dummy audio with ffmpeg.")
    log(f"Dummy audio created: {AUDIO_PATH}")


def create_video(ffmpeg_bin: str) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg_bin,
        "-y",
        "-f",
        "lavfi",
        "-i",
        "color=c=black:s=1280x720:r=30",
        "-i",
        str(AUDIO_PATH),
        "-shortest",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        str(VIDEO_PATH),
    ]
    run_cmd(cmd, "Failed to create output video with ffmpeg.")
    log(f"Video created: {VIDEO_PATH}")


def main() -> int:
    try:
        ffmpeg_bin = require_ffmpeg()
        text = ensure_book_file()
        used_tts = tts_with_openai(text)
        if not used_tts:
            create_dummy_audio(ffmpeg_bin)
        create_video(ffmpeg_bin)
        log("Pipeline completed successfully.")
        return 0
    except RuntimeError as exc:
        log(f"ERROR: {exc}")
        return 1
    except Exception as exc:  # Last-resort guard for unexpected errors.
        log(f"Unexpected ERROR: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())

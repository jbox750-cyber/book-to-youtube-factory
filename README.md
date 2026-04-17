# book-to-youtube-factory

A minimal, runnable pipeline to turn a text file into a basic audiobook-style video.

## What this script does

`run_book_to_youtube.py` runs end-to-end and is designed not to crash on common setup gaps:

1. Ensures `/input/book.txt` exists (creates it with example content if missing).
2. Checks that `ffmpeg` is installed.
3. Tries OpenAI text-to-speech if `OPENAI_API_KEY` is available.
4. Falls back to dummy silent audio if OpenAI TTS cannot run.
5. Builds `/output/book_video.mp4` with ffmpeg.

## Prerequisites

- Python 3.10+
- `ffmpeg` installed and available on `PATH`

### Install ffmpeg

#### macOS (Homebrew)
```bash
brew install ffmpeg
```

#### Ubuntu / Debian
```bash
sudo apt update
sudo apt install -y ffmpeg
```

#### Windows (winget)
```powershell
winget install --id Gyan.FFmpeg -e
```

Then verify:
```bash
ffmpeg -version
```

## Setup

(Optional) create a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

Install Python dependency for OpenAI TTS:

```bash
pip install openai
```

Set your OpenAI API key (only needed for real TTS output):

```bash
export OPENAI_API_KEY="your_api_key_here"
```

## Run

```bash
python run_book_to_youtube.py
```

Outputs:

- `/input/book.txt` (auto-created if missing)
- `/output/narration.wav`
- `/output/book_video.mp4`

## Notes

- If `OPENAI_API_KEY` is missing or TTS fails, the script still completes by generating dummy audio.
- If ffmpeg is missing, the script prints a clear error and exits cleanly.

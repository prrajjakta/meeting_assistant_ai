# Meeting Assistant AI

An end-to-end AI pipeline that converts raw meeting audio (`.mp3` or `.wav`) into timestamped transcripts and verified, structured JSON extracts of **action items**, **decisions**, and **open questions**.

## Key Features
- **Large Audio Chunking & Deduplication:** Uses `ffmpeg` (`imageio-ffmpeg`) to normalize audio to 16 kHz mono WAV and splits long recordings into 10-minute overlapping chunks (`600s` + `5s` overlap) to stay safely under API file-size limits without cutting off mid-sentence speech.
- **Timestamped Speech-to-Text:** Transcribes audio chunks via **Groq** (`whisper-large-v3` by default) with verbose segment timestamps and midpoint filtering to eliminate duplicate overlap text.
- **Schema-Enforced LLM Extraction:** Uses **Google GenAI** (`gemini-3.8-flash` by default) with **Pydantic** structured outputs to extract `action_items` (task, owner, deadline, active/cancelled status, supporting line IDs), `decisions`, and `open_questions`.
- **Deterministic Hallucination Guardrails:** Cross-checks every extracted item against the original transcript lines using regex boundary matching (`said()`)—automatically stripping unsupported line references and resetting unverified owners or deadlines to `"unknown"`.
- **SHA-256 Caching:** Hashes input audio files (`output/<filename>-<sha256_prefix>/`) so re-running the script on the same recording reuses `transcript.json` instead of paying for duplicate transcription calls.

## Tech Stack
- **Language:** Python 3
- **Speech-to-Text:** Groq API (`whisper-large-v3`)
- **LLM & Structured Outputs:** Google GenAI SDK (`google-genai`), Pydantic
- **Audio Processing:** `imageio-ffmpeg`, Python `wave`
- **Configuration:** `python-dotenv`

## Project Structure
```text
meeting_assistant_ai/
├── main.py              # Audio chunking, Groq transcription, Gemini extraction, and verification pipeline
├── requirements.txt     # Python dependencies
├── .gitignore           # Excludes virtual environments, .env secrets, audio files, and generated outputs
└── README.md            # Project documentation

## Review app

`app.py` is a Streamlit screen to play, edit, approve, delete and restore items. Reviews are saved in SQLite (`database.py`).

## Run
1. `pip install -r requirements.txt`
2. Add `GROQ_API_KEY` and `GEMINI_API_KEY` to `.env`
3. `streamlit run app.py`

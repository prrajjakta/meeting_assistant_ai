"""MeetMind — FastAPI backend for Vercel Serverless Deployment."""
import base64
import os
import re
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import core
import main
import summary

# Use /tmp on Vercel since the deployment filesystem is read-only
BASE_OUT = Path("/tmp/output")
BASE_OUT.mkdir(parents=True, exist_ok=True)
core.OUTPUT = BASE_OUT  # redirect core.py caching to /tmp

app = FastAPI(title="MeetMind — Sarvam AI")


class TranslateReq(BaseModel):
    text: str
    target_lang: str
    folder_name: str


class TtsReq(BaseModel):
    text: str
    target_lang: str
    folder_name: str
    speaker: str = "shubh"


class SummaryReq(BaseModel):
    folder_name: str
    lines: list[dict]


class ReviewReq(BaseModel):
    folder_name: str
    review: dict


@app.get("/")
def serve_home():
    return FileResponse("static/index.html")


@app.post("/api/upload")
async def upload_meeting(file: UploadFile = File(...)):
    name = file.filename or "meeting.mp3"
    suffix = Path(name).suffix.lower()
    if suffix not in (".mp3", ".wav", ".txt"):
        raise HTTPException(status_code=400, detail="Only .mp3, .wav, or .txt files are supported.")

    data = await file.read()
    is_text = suffix == ".txt"

    missing = [
        k for k in (("GEMINI_API_KEY",) if is_text else ("SARVAM_API_KEY", "GEMINI_API_KEY"))
        if not os.getenv(k)
    ]
    if missing:
        raise HTTPException(status_code=500, detail=f"Missing env vars: {', '.join(missing)}")

    folder = core.folder_for(name, data)
    folder.mkdir(parents=True, exist_ok=True)
    audio_path = folder / f"source{suffix}"
    if not audio_path.exists():
        audio_path.write_bytes(data)

    transcript_file = folder / "transcript.json"
    items_file = folder / "items.json"

    try:
        if is_text and not transcript_file.exists():
            rows = [r.strip() for r in data.decode("utf-8-sig", errors="replace").splitlines() if r.strip()]
            if len(rows) == 1:
                rows = re.split(r"(?<=[.?!])\s+", rows[0])
            core.write(
                transcript_file,
                [{"id": n, "start": 0, "end": 0, "text": r} for n, r in enumerate(rows, 1)],
            )
        elif not transcript_file.exists():
            transcript = main.transcribe(audio_path)
            core.write(transcript_file, transcript)

        transcript = core.read(transcript_file)
        if not transcript:
            raise HTTPException(status_code=400, detail="No speech detected in audio.")

        if not items_file.exists():
            items = main.extract(transcript)
            core.write(items_file, items)

        review = core.load_review(folder)
        sum_data = core.read(folder / "summary.json") if (folder / "summary.json").exists() else None
    except HTTPException:
        raise
    except Exception as err:
        raise HTTPException(status_code=500, detail=str(err))

    return {
        "filename": name,
        "folder_name": folder.name,
        "is_text": is_text,
        "lines": transcript,
        "review": review,
        "summary": sum_data,
        "languages": core.LANGUAGES,
        "followup": core.follow_up(review),
    }


@app.post("/api/translate")
def api_translate(req: TranslateReq):
    folder = BASE_OUT / req.folder_name
    folder.mkdir(parents=True, exist_ok=True)
    try:
        translated = core.translate_text(req.text, req.target_lang, folder)
        return {"text": translated}
    except Exception as err:
        raise HTTPException(status_code=500, detail=str(err))


@app.post("/api/tts")
def api_tts(req: TtsReq):
    folder = BASE_OUT / req.folder_name
    folder.mkdir(parents=True, exist_ok=True)
    try:
        audio_bytes = core.text_to_speech(req.text, req.target_lang, folder, req.speaker)
        b64 = base64.b64encode(audio_bytes).decode("ascii")
        return {"audio_url": f"data:audio/wav;base64,{b64}"}
    except Exception as err:
        raise HTTPException(status_code=500, detail=str(err))


@app.post("/api/summary")
def api_summary(req: SummaryReq):
    folder = BASE_OUT / req.folder_name
    folder.mkdir(parents=True, exist_ok=True)
    try:
        res = summary.summarise(folder, req.lines)
        return {"summary": res}
    except Exception as err:
        raise HTTPException(status_code=500, detail=str(err))


@app.post("/api/review")
def api_review(req: ReviewReq):
    folder = BASE_OUT / req.folder_name
    folder.mkdir(parents=True, exist_ok=True)
    core.save_review(folder, req.review)
    return {"followup": core.follow_up(req.review)}


app.mount("/static", StaticFiles(directory="static"), name="static")
"""Saved files and review logic. No Streamlit here, so another screen can reuse it."""
import hashlib, json, os
from pathlib import Path
from uuid import uuid4
from sarvamai import SarvamAI
import database

GROUPS = ("action_items", "decisions", "open_questions")

LANGUAGES = {
    "English": "en-IN",
    "Hindi": "hi-IN",
    "Marathi": "mr-IN",
    "Tamil": "ta-IN",
    "Telugu": "te-IN",
    "Bengali": "bn-IN",
    "Kannada": "kn-IN",
    "Malayalam": "ml-IN",
    "Gujarati": "gu-IN",
    "Punjabi": "pa-IN",
    "Odia": "od-IN",
}

def folder_for(name, data):
    """Same folder name that main.py uses, so earlier results are found."""
    return Path("output") / f"{Path(name).stem}-{hashlib.sha256(data).hexdigest()[:8]}"

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")

def save_review(folder, review):
    database.save_review(folder.name, review)

def load_review(folder):
    """Database first. Otherwise import the old review.json or the model's answer."""
    saved = database.load_review(folder.name)
    if saved:
        return saved
    old = folder / "review.json"
    if old.exists():
        review = read(old)
    else:
        items = read(folder / "items.json")
        review = {g: [{**item, "uid": uuid4().hex, "approved": False} for item in items[g]] for g in GROUPS}
    save_review(folder, review)
    return review

def follow_up(review):
    chosen = [i for i in review["action_items"] if i["approved"] and i["status"] != "cancelled" and not i.get("deleted")]
    if not chosen:
        return "No approved active action items yet."
    return "\n".join(["Follow-up", ""] + [f"- {i['owner']}: {i['task']} (deadline: {i['deadline']})" for i in chosen])

def translate_text(text: str, target_code: str, folder: Path | None = None) -> str:
    if not text or not text.strip() or target_code == "en-IN":
        return text

    api_key = os.getenv("SARVAM_API_KEY")
    if not api_key:
        raise ValueError("Missing SARVAM_API_KEY in .env")

    cache_file = folder / "translations.json" if folder else None
    cache = read(cache_file) if (cache_file and cache_file.exists()) else {}
    cache_key = f"{target_code}:{hashlib.sha256(text.encode('utf-8')).hexdigest()[:12]}"
    if cache_key in cache:
        return cache[cache_key]

    client = SarvamAI(api_subscription_key=api_key)
    chunks, current = [], ""
    for line in text.splitlines(keepends=True):
        if len(current) + len(line) > 950:
            chunks.append(current)
            current = line
        else:
            current += line
    if current:
        chunks.append(current)

    translated = "".join(
        client.text.translate(
            input=c,
            source_language_code="auto",
            target_language_code=target_code,
            mode="modern-colloquial",
        ).translated_text
        for c in chunks
        if c.strip()
    )

    if cache_file:
        cache[cache_key] = translated
        write(cache_file, cache)
    return translated
import base64

def text_to_speech(text: str, target_code: str, folder: Path | None = None, speaker: str = "shubh") -> bytes:
    """Convert text to WAV bytes using Sarvam Bulbul TTS with optional file caching."""
    if not text or not text.strip():
        raise ValueError("Nothing to read aloud.")

    api_key = os.getenv("SARVAM_API_KEY")
    if not api_key:
        raise ValueError("Missing SARVAM_API_KEY in .env")

    # Bulbul v2/v3 limit is 1,500–2,500 chars; keep it safe at 1,400 chars
    clean_text = text.strip()[:1400]

    cache_file = None
    if folder:
        audio_hash = hashlib.sha256(f"{target_code}:{speaker}:{clean_text}".encode("utf-8")).hexdigest()[:12]
        cache_file = folder / f"tts_{target_code}_{audio_hash}.wav"
        if cache_file.exists():
            return cache_file.read_bytes()

    client = SarvamAI(api_subscription_key=api_key)
    response = client.text_to_speech.convert(
        text=clean_text,
        language_code=target_code,
        speaker=speaker,
        model="bulbul:v3",
    )

    # Response returns base64-encoded WAV chunks in response.audios
    audio_bytes = b"".join(base64.b64decode(chunk) for chunk in response.audios)

    if cache_file:
        cache_file.write_bytes(audio_bytes)
    return audio_bytes
"""Saved files and review logic. No Streamlit here, so another screen can reuse it."""
import hashlib, json
from pathlib import Path
from uuid import uuid4

GROUPS = ("action_items", "decisions", "open_questions")

def folder_for(name, data):
    """Same folder name that main.py uses, so earlier results are found."""
    return Path("output") / f"{Path(name).stem}-{hashlib.sha256(data).hexdigest()[:8]}"

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")

def load_review(folder):
    """review.json holds your edits. items.json stays as the model's answer."""
    path = folder / "review.json"
    if path.exists():
        return read(path)
    items = read(folder / "items.json")
    review = {g: [{**item, "uid": uuid4().hex, "approved": False} for item in items[g]] for g in GROUPS}
    write(path, review)
    return review

def follow_up(review):
    chosen = [i for i in review["action_items"] if i["approved"] and i["status"] != "cancelled"]
    if not chosen:
        return "No approved active action items yet."
    return "\n".join(["Follow-up", ""] + [f"- {i['owner']}: {i['task']} (deadline: {i['deadline']})" for i in chosen])

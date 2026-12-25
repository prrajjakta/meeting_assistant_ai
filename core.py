"""Saved files and review logic. No Streamlit here, so another screen can reuse it."""
import hashlib, json
from pathlib import Path
from uuid import uuid4
import database 

GROUPS = ("action_items", "decisions", "open_questions")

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

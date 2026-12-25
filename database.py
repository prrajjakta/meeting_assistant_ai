"""Stores reviewed items in SQLite."""
import json
import sqlite3
from contextlib import closing

DB = "meetmind.db"
GROUPS = ("action_items", "decisions", "open_questions")


def connect():
    conn = sqlite3.connect(DB)
    conn.execute("""CREATE TABLE IF NOT EXISTS items (
        uid TEXT PRIMARY KEY,
        recording TEXT NOT NULL,
        kind TEXT NOT NULL,
        data TEXT NOT NULL)""")
    return conn

def save_review(recording, review):
    with closing(connect()) as conn, conn:
        for kind in GROUPS:
            for item in review[kind]:
                conn.execute(
                    """INSERT INTO items (uid, recording, kind, data) VALUES (?, ?, ?, ?)
                       ON CONFLICT(uid) DO UPDATE SET data = excluded.data""",
                    (item["uid"], recording, kind, json.dumps(item)))


def load_review(recording):
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT kind, data FROM items WHERE recording = ? ORDER BY rowid",
            (recording,)).fetchall()
    if not rows:
        return None
    review = {kind: [] for kind in GROUPS}
    for kind, data in rows:
        review[kind].append(json.loads(data))
    return review
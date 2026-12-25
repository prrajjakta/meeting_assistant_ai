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
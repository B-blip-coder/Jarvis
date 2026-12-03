"""SQLite-хранилище результатов мониторинга."""
import hashlib
import json
import sqlite3
from contextlib import contextmanager

DB_PATH = "jarvis.db"


@contextmanager
def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()


def init_db():
    with conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS games (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hash TEXT UNIQUE,
            pgn TEXT,
            summary_json TEXT,
            greeted INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")


def _hash(pgn: str) -> str:
    return hashlib.sha1(pgn.strip().encode()).hexdigest()


def has_game(pgn: str) -> bool:
    with conn() as c:
        return c.execute("SELECT 1 FROM games WHERE hash=?", (_hash(pgn),)).fetchone() is not None


def is_empty() -> bool:
    with conn() as c:
        return c.execute("SELECT 1 FROM games LIMIT 1").fetchone() is None


def save_game(pgn: str, summary: dict, greeted: bool = False):
    with conn() as c:
        cur = c.execute(
            "INSERT OR IGNORE INTO games(hash, pgn, summary_json, greeted) VALUES (?,?,?,?)",
            (_hash(pgn), pgn, json.dumps(summary, ensure_ascii=False), int(greeted)))
        return cur.rowcount > 0  # False, если партия уже была


def get_unseen():
    with conn() as c:
        rows = c.execute("SELECT id, summary_json FROM games WHERE greeted=0 ORDER BY id").fetchall()
    return [(r["id"], json.loads(r["summary_json"])) for r in rows]


def get_last_pgn():
    with conn() as c:
        r = c.execute("SELECT pgn FROM games ORDER BY id DESC LIMIT 1").fetchone()
    return r["pgn"] if r else None


def mark_greeted(ids):
    with conn() as c:
        c.executemany("UPDATE games SET greeted=1 WHERE id=?", [(i,) for i in ids])
      

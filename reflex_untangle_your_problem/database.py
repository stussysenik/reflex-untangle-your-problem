"""Local SQLite persistent storage for run history.

Maintains a history of brain dumps and their deconstructed itineraries.
"""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "history.db"


def init_db() -> None:
    """Initialize SQLite database and verify the history table structure."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS history_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp REAL,
                session_id TEXT,
                brain_dump TEXT,
                menu_json TEXT
            )
            """
        )
        conn.commit()


def save_run(session_id: str, brain_dump: str, items: list[dict], signals: dict) -> int:
    """Save a successful deconstruction run in the history table."""
    init_db()  # Ensure table exists
    menu_data = {"items": items, "signals": signals}
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO history_runs (timestamp, session_id, brain_dump, menu_json)
            VALUES (?, ?, ?, ?)
            """,
            (time.time(), session_id, brain_dump, json.dumps(menu_data)),
        )
        conn.commit()
        return cursor.lastrowid or 0


def get_all_runs() -> list[dict]:
    """Retrieve all history runs ordered from newest to oldest."""
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT id, timestamp, session_id, brain_dump, menu_json FROM history_runs ORDER BY timestamp DESC")
        rows = cursor.fetchall()
        return [dict(r) for r in rows]


def get_run_by_id(run_id: int) -> dict | None:
    """Retrieve a single history run by ID."""
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, timestamp, session_id, brain_dump, menu_json FROM history_runs WHERE id = ?",
            (run_id,),
        )
        row = cursor.fetchone()
        return dict(row) if row else None

# database.py — SQLite operations for rejected companies

from __future__ import annotations
from typing import List
import sqlite3
import os
from datetime import date

DB_PATH = os.path.join(os.path.dirname(__file__), "output", "rejected.db")


def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    return sqlite3.connect(DB_PATH)


def initialize_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS rejected_companies (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                company_name     TEXT NOT NULL,
                rejection_stage  TEXT NOT NULL,
                rejection_date   TEXT NOT NULL,
                reason_codes     TEXT NOT NULL,
                details          TEXT
            )
        """)
        conn.commit()


def insert_rejection(company_name: str, stage: str, reason_codes: List[str], details: str = ""):
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO rejected_companies
                (company_name, rejection_stage, rejection_date, reason_codes, details)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                company_name,
                stage,
                date.today().isoformat(),
                ",".join(reason_codes),
                details,
            ),
        )
        conn.commit()


def get_all_rejections() -> List[dict]:
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT * FROM rejected_companies ORDER BY id").fetchall()
        return [dict(row) for row in rows]


def clear_rejections():
    """Truncate the table — useful for re-running the pipeline cleanly."""
    with get_connection() as conn:
        conn.execute("DELETE FROM rejected_companies")
        conn.commit()

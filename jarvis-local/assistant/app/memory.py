import os
import sqlite3
from typing import List, Tuple


def _connect(sqlite_path: str) -> sqlite3.Connection:
    os.makedirs(os.path.dirname(sqlite_path), exist_ok=True)
    conn = sqlite3.connect(sqlite_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(sqlite_path: str) -> None:
    conn = _connect(sqlite_path)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_messages_conversation_created_at ON messages(conversation_id, created_at);"
        )

        # Notas persistentes para as capabilities notes.*.
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                title TEXT,
                content TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_notes_conversation_created_at ON notes(conversation_id, created_at);"
        )

        conn.commit()
    finally:
        conn.close()


def add_message(sqlite_path: str, conversation_id: str, role: str, content: str) -> None:
    conn = _connect(sqlite_path)
    try:
        conn.execute(
            "INSERT INTO messages (conversation_id, role, content) VALUES (?, ?, ?);",
            (conversation_id, role, content),
        )
        conn.commit()
    finally:
        conn.close()


def get_recent_messages(
    sqlite_path: str, conversation_id: str, limit: int = 12
) -> List[Tuple[str, str]]:
    conn = _connect(sqlite_path)
    try:
        rows = conn.execute(
            """
            SELECT role, content
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id DESC
            LIMIT ?;
            """,
            (conversation_id, limit),
        ).fetchall()
        # Reverse so oldest->newest for the prompt.
        return [(row["role"], row["content"]) for row in reversed(rows)]
    finally:
        conn.close()


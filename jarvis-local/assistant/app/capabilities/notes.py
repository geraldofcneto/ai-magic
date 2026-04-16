import os
import sqlite3
from typing import Any, Dict, List, Optional

from .registry import CapabilitySpec


NOTES_CREATE_SPEC = CapabilitySpec(
    name="notes.create",
    description="Create a local note tied to a conversation/user scope.",
    schema={"conversation_id": "str", "content": "str", "title": "str?"},
)

NOTES_LIST_SPEC = CapabilitySpec(
    name="notes.list",
    description="List recent notes for a conversation/user scope.",
    schema={"conversation_id": "str",},
)


def _connect(sqlite_path: str) -> sqlite3.Connection:
    os.makedirs(os.path.dirname(sqlite_path), exist_ok=True)
    conn = sqlite3.connect(sqlite_path)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_notes_table(sqlite_path: str) -> None:
    conn = _connect(sqlite_path)
    try:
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


def notes_create(sqlite_path: str, args: Dict[str, Any]) -> Dict[str, Any]:
    ensure_notes_table(sqlite_path)
    conversation_id = str(args["conversation_id"])
    content = str(args["content"])
    title = args.get("title")
    if title is not None:
        title = str(title)

    conn = _connect(sqlite_path)
    try:
        cur = conn.execute(
            "INSERT INTO notes (conversation_id, title, content) VALUES (?, ?, ?);",
            (conversation_id, title, content),
        )
        conn.commit()
        note_id = int(cur.lastrowid)
        return {"note_id": note_id, "conversation_id": conversation_id, "title": title, "content": content}
    finally:
        conn.close()


def notes_list(sqlite_path: str, args: Dict[str, Any]) -> Dict[str, Any]:
    ensure_notes_table(sqlite_path)
    conversation_id = str(args["conversation_id"])

    conn = _connect(sqlite_path)
    try:
        rows = conn.execute(
            """
            SELECT id, title, content, created_at
            FROM notes
            WHERE conversation_id = ?
            ORDER BY id DESC
            LIMIT 20;
            """,
            (conversation_id,),
        ).fetchall()
        items: List[Dict[str, Any]] = []
        for r in rows:
            items.append(
                {
                    "id": int(r["id"]),
                    "title": r["title"],
                    "content": r["content"],
                    "created_at": str(r["created_at"]),
                }
            )
        return {"conversation_id": conversation_id, "notes": items}
    finally:
        conn.close()


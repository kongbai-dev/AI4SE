from __future__ import annotations

import re
import sqlite3
import threading
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Memory:
    key: str
    content: str
    tags: str = ""


class MemoryStore:
    """Cross-session project memory with deterministic lexical retrieval."""

    def __init__(self, database_path: Path):
        database_path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(database_path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        with self.connection:
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    key TEXT PRIMARY KEY, content TEXT NOT NULL, tags TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)

    def remember(self, key: str, content: str, tags: str = "") -> None:
        if not key.strip() or not content.strip():
            raise ValueError("Memory key and content must not be blank")
        with self._lock, self.connection:
            self.connection.execute(
                """
                INSERT INTO memories(key, content, tags) VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET content=excluded.content, tags=excluded.tags,
                    updated_at=CURRENT_TIMESTAMP
            """,
                (key.strip(), content.strip(), tags.strip()),
            )

    def forget(self, key: str) -> bool:
        with self._lock, self.connection:
            cursor = self.connection.execute("DELETE FROM memories WHERE key=?", (key,))
        return cursor.rowcount > 0

    def search(self, query: str, limit: int = 5) -> list[Memory]:
        terms = {term.lower() for term in re.findall(r"[\w.-]+", query) if len(term) > 1}
        with self._lock:
            rows = self.connection.execute("SELECT key, content, tags FROM memories").fetchall()
        scored: list[tuple[int, str, Memory]] = []
        for row in rows:
            memory = Memory(row["key"], row["content"], row["tags"])
            haystack = f"{memory.key} {memory.content} {memory.tags}".lower()
            score = sum(2 if term in memory.key.lower() else 1 for term in terms if term in haystack)
            if score:
                scored.append((score, memory.key, memory))
        scored.sort(key=lambda item: (-item[0], item[1]))
        return [item[2] for item in scored[:limit]]

    def close(self) -> None:
        with self._lock:
            self.connection.close()

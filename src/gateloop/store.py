from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path
from typing import Any

from .models import Action, Task, TaskStatus


class TaskStore:
    def __init__(self, database_path: Path):
        database_path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(database_path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        with self.connection:
            self.connection.executescript("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY, goal TEXT NOT NULL, workspace TEXT NOT NULL,
                    status TEXT NOT NULL, step_count INTEGER NOT NULL, max_steps INTEGER NOT NULL,
                    pending_action TEXT, error TEXT, result TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT NOT NULL,
                    kind TEXT NOT NULL, payload TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(task_id) REFERENCES tasks(id)
                );
            """)

    def save(self, task: Task) -> None:
        pending = json.dumps(task.pending_action.to_dict()) if task.pending_action else None
        with self._lock, self.connection:
            self.connection.execute(
                """
                INSERT INTO tasks(
                    id, goal, workspace, status, step_count, max_steps,
                    pending_action, error, result
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET status=excluded.status, step_count=excluded.step_count,
                    pending_action=excluded.pending_action, error=excluded.error, result=excluded.result,
                    updated_at=CURRENT_TIMESTAMP
            """,
                (
                    task.id,
                    task.goal,
                    task.workspace,
                    task.status.value,
                    task.step_count,
                    task.max_steps,
                    pending,
                    task.error,
                    task.result,
                ),
            )

    def get(self, task_id: str) -> Task | None:
        with self._lock:
            row = self.connection.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return self._row_to_task(row) if row else None

    def list(self, limit: int = 50) -> list[Task]:
        with self._lock:
            rows = self.connection.execute(
                "SELECT * FROM tasks ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [self._row_to_task(row) for row in rows]

    def add_event(self, task_id: str, kind: str, payload: dict[str, Any]) -> None:
        with self._lock, self.connection:
            self.connection.execute(
                "INSERT INTO events(task_id, kind, payload) VALUES (?, ?, ?)",
                (task_id, kind, json.dumps(payload, ensure_ascii=False)),
            )

    def events(self, task_id: str) -> list[dict[str, Any]]:
        with self._lock:
            rows = self.connection.execute(
                "SELECT kind, payload, created_at FROM events WHERE task_id=? ORDER BY id", (task_id,)
            ).fetchall()
        return [
            {"kind": row["kind"], "payload": json.loads(row["payload"]), "created_at": row["created_at"]}
            for row in rows
        ]

    def close(self) -> None:
        with self._lock:
            self.connection.close()

    @staticmethod
    def _row_to_task(row: sqlite3.Row) -> Task:
        pending = Action.from_dict(json.loads(row["pending_action"])) if row["pending_action"] else None
        return Task(
            row["id"],
            row["goal"],
            row["workspace"],
            TaskStatus(row["status"]),
            row["step_count"],
            row["max_steps"],
            pending,
            row["error"],
            row["result"],
        )

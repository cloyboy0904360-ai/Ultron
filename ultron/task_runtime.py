"""Durable, agent-scoped task queue with leases and bounded retries."""
from __future__ import annotations

import json
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from pathlib import Path
from typing import Any

from ultron.agent_registry import get_agent, resolve_operation


class TaskStatus(StrEnum):
    READY = "READY"
    CLAIMED = "CLAIMED"
    RUNNING = "RUNNING"
    HANDOFF = "HANDOFF"
    VERIFYING = "VERIFYING"
    VERIFIED = "VERIFIED"
    BLOCKED = "BLOCKED"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    FAILED = "FAILED"
    PAUSED = "PAUSED"


_TRANSITIONS: dict[TaskStatus, frozenset[TaskStatus]] = {
    TaskStatus.READY: frozenset({TaskStatus.CLAIMED, TaskStatus.PAUSED, TaskStatus.FAILED}),
    TaskStatus.CLAIMED: frozenset({
        TaskStatus.RUNNING, TaskStatus.READY, TaskStatus.BLOCKED,
        TaskStatus.AWAITING_APPROVAL, TaskStatus.FAILED, TaskStatus.PAUSED,
    }),
    TaskStatus.RUNNING: frozenset({
        TaskStatus.HANDOFF, TaskStatus.VERIFYING, TaskStatus.BLOCKED,
        TaskStatus.AWAITING_APPROVAL, TaskStatus.FAILED, TaskStatus.PAUSED,
    }),
    TaskStatus.HANDOFF: frozenset({TaskStatus.VERIFYING, TaskStatus.BLOCKED, TaskStatus.FAILED}),
    TaskStatus.VERIFYING: frozenset({
        TaskStatus.VERIFIED, TaskStatus.BLOCKED, TaskStatus.FAILED,
    }),
    TaskStatus.BLOCKED: frozenset({TaskStatus.READY, TaskStatus.PAUSED, TaskStatus.FAILED}),
    TaskStatus.AWAITING_APPROVAL: frozenset({TaskStatus.READY, TaskStatus.PAUSED, TaskStatus.FAILED}),
    TaskStatus.PAUSED: frozenset({TaskStatus.READY, TaskStatus.FAILED}),
    TaskStatus.VERIFIED: frozenset(),
    TaskStatus.FAILED: frozenset(),
}


@dataclass(frozen=True, slots=True)
class TaskRecord:
    task_id: str
    agent_id: str
    operation: str
    input_data: dict[str, Any]
    status: TaskStatus
    attempt: int
    idempotency_key: str
    created_at: str
    updated_at: str
    lease_expires_at: str | None = None


def _utc(value: datetime | None = None) -> datetime:
    current = value or datetime.now(UTC)
    if current.tzinfo is None:
        raise ValueError("timestamps must be timezone-aware")
    return current.astimezone(UTC)


def _iso(value: datetime | None = None) -> str:
    return _utc(value).isoformat()


class TaskStore:
    """SQLite queue; each claim is serialized with BEGIN IMMEDIATE."""

    def __init__(self, path: str | Path, max_attempts: int = 3) -> None:
        if type(max_attempts) is not int or max_attempts < 1:
            raise ValueError("max_attempts must be a positive integer")
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.max_attempts = max_attempts
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize(self) -> None:
        with self._connect() as db:
            db.execute("PRAGMA journal_mode = WAL")
            db.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    agent_id TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    input_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    attempt INTEGER NOT NULL DEFAULT 0,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    lease_expires_at TEXT
                )
                """
            )
            db.execute(
                """
                CREATE TABLE IF NOT EXISTS task_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT NOT NULL REFERENCES tasks(task_id),
                    status TEXT NOT NULL,
                    occurred_at TEXT NOT NULL,
                    detail TEXT NOT NULL DEFAULT ''
                )
                """
            )

    @staticmethod
    def _record(row: sqlite3.Row) -> TaskRecord:
        return TaskRecord(
            task_id=row["task_id"],
            agent_id=row["agent_id"],
            operation=row["operation"],
            input_data=json.loads(row["input_json"]),
            status=TaskStatus(row["status"]),
            attempt=row["attempt"],
            idempotency_key=row["idempotency_key"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            lease_expires_at=row["lease_expires_at"],
        )

    def submit(
        self,
        agent_id: str,
        operation: str,
        input_data: dict[str, Any],
        idempotency_key: str | None = None,
        now: datetime | None = None,
    ) -> TaskRecord:
        agent = get_agent(agent_id)
        resolve_operation(agent.agent_id, operation)
        if not isinstance(input_data, dict):
            raise TypeError("task input must be a JSON object")
        idempotency_key = idempotency_key or str(uuid.uuid4())
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise ValueError("idempotency_key must be a non-empty string")
        try:
            input_json = json.dumps(input_data, sort_keys=True, separators=(",", ":"))
        except (TypeError, ValueError) as exc:
            raise ValueError("task input must contain JSON-compatible values") from exc
        timestamp = _iso(now)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                "SELECT * FROM tasks WHERE idempotency_key = ?", (idempotency_key,)
            ).fetchone()
            if existing is not None:
                if (
                    existing["agent_id"] != agent.agent_id
                    or existing["operation"] != operation
                    or existing["input_json"] != input_json
                ):
                    raise ValueError("idempotency key was already used for a different task")
                db.commit()
                return self._record(existing)
            task_id = str(uuid.uuid4())
            db.execute(
                """
                INSERT INTO tasks (
                    task_id, agent_id, operation, input_json, status,
                    attempt, idempotency_key, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, 0, ?, ?, ?)
                """,
                (
                    task_id, agent.agent_id, operation, input_json,
                    TaskStatus.READY.value, idempotency_key, timestamp, timestamp,
                ),
            )
            db.execute(
                "INSERT INTO task_events (task_id, status, occurred_at, detail) VALUES (?, ?, ?, ?)",
                (task_id, TaskStatus.READY.value, timestamp, "submitted"),
            )
            row = db.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,)).fetchone()
            db.commit()
            return self._record(row)

    def claim(
        self,
        agent_id: str,
        lease_seconds: int = 300,
        now: datetime | None = None,
    ) -> TaskRecord | None:
        agent = get_agent(agent_id)
        if type(lease_seconds) is not int or lease_seconds < 1:
            raise ValueError("lease_seconds must be a positive integer")
        current = _utc(now)
        timestamp = current.isoformat()
        expiry = (current + timedelta(seconds=lease_seconds)).isoformat()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            expired = db.execute(
                """
                SELECT task_id, attempt FROM tasks
                WHERE agent_id = ? AND status IN (?, ?)
                  AND lease_expires_at IS NOT NULL AND lease_expires_at <= ?
                """,
                (agent.agent_id, TaskStatus.CLAIMED.value, TaskStatus.RUNNING.value, timestamp),
            ).fetchall()
            for row in expired:
                if row["attempt"] >= self.max_attempts:
                    db.execute(
                        "UPDATE tasks SET status = ?, lease_expires_at = NULL, updated_at = ? WHERE task_id = ?",
                        (TaskStatus.FAILED.value, timestamp, row["task_id"]),
                    )
                    db.execute(
                        "INSERT INTO task_events (task_id, status, occurred_at, detail) VALUES (?, ?, ?, ?)",
                        (row["task_id"], TaskStatus.FAILED.value, timestamp, "lease expired; retry ceiling reached"),
                    )
                else:
                    db.execute(
                        "UPDATE tasks SET status = ?, lease_expires_at = NULL, updated_at = ? WHERE task_id = ?",
                        (TaskStatus.READY.value, timestamp, row["task_id"]),
                    )
                    db.execute(
                        "INSERT INTO task_events (task_id, status, occurred_at, detail) VALUES (?, ?, ?, ?)",
                        (row["task_id"], TaskStatus.READY.value, timestamp, "expired lease reclaimed"),
                    )
            row = db.execute(
                """
                SELECT * FROM tasks
                WHERE agent_id = ? AND status = ?
                ORDER BY created_at, task_id LIMIT 1
                """,
                (agent.agent_id, TaskStatus.READY.value),
            ).fetchone()
            if row is None:
                db.commit()
                return None
            attempt = row["attempt"] + 1
            db.execute(
                """
                UPDATE tasks SET status = ?, attempt = ?, lease_expires_at = ?, updated_at = ?
                WHERE task_id = ? AND status = ?
                """,
                (TaskStatus.CLAIMED.value, attempt, expiry, timestamp, row["task_id"], TaskStatus.READY.value),
            )
            db.execute(
                "INSERT INTO task_events (task_id, status, occurred_at, detail) VALUES (?, ?, ?, ?)",
                (row["task_id"], TaskStatus.CLAIMED.value, timestamp, f"attempt {attempt}"),
            )
            claimed = db.execute(
                "SELECT * FROM tasks WHERE task_id = ?", (row["task_id"],)
            ).fetchone()
            db.commit()
            return self._record(claimed)

    def heartbeat(self, task_id: str, lease_seconds: int = 300, now: datetime | None = None) -> TaskRecord:
        if type(lease_seconds) is not int or lease_seconds < 1:
            raise ValueError("lease_seconds must be a positive integer")
        current = _utc(now)
        timestamp = current.isoformat()
        expiry = (current + timedelta(seconds=lease_seconds)).isoformat()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,)).fetchone()
            if row is None:
                raise KeyError(f"unknown task: {task_id}")
            if TaskStatus(row["status"]) not in {TaskStatus.CLAIMED, TaskStatus.RUNNING}:
                raise ValueError("only claimed or running tasks can renew a lease")
            db.execute(
                "UPDATE tasks SET lease_expires_at = ?, updated_at = ? WHERE task_id = ?",
                (expiry, timestamp, task_id),
            )
            updated = db.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,)).fetchone()
            db.commit()
            return self._record(updated)

    def transition(
        self,
        task_id: str,
        new_status: TaskStatus,
        detail: str = "",
        now: datetime | None = None,
    ) -> TaskRecord:
        if not isinstance(new_status, TaskStatus):
            new_status = TaskStatus(new_status)
        timestamp = _iso(now)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,)).fetchone()
            if row is None:
                raise KeyError(f"unknown task: {task_id}")
            current = TaskStatus(row["status"])
            if new_status not in _TRANSITIONS[current]:
                raise ValueError(f"invalid task transition: {current.value} -> {new_status.value}")
            lease = row["lease_expires_at"]
            if new_status not in {TaskStatus.CLAIMED, TaskStatus.RUNNING}:
                lease = None
            db.execute(
                "UPDATE tasks SET status = ?, lease_expires_at = ?, updated_at = ? WHERE task_id = ?",
                (new_status.value, lease, timestamp, task_id),
            )
            db.execute(
                "INSERT INTO task_events (task_id, status, occurred_at, detail) VALUES (?, ?, ?, ?)",
                (task_id, new_status.value, timestamp, detail),
            )
            updated = db.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,)).fetchone()
            db.commit()
            return self._record(updated)

    def get(self, task_id: str) -> TaskRecord:
        with self._connect() as db:
            row = db.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,)).fetchone()
        if row is None:
            raise KeyError(f"unknown task: {task_id}")
        return self._record(row)

    def list_ready(self, agent_id: str | None = None) -> list[TaskRecord]:
        with self._connect() as db:
            if agent_id is None:
                rows = db.execute(
                    "SELECT * FROM tasks WHERE status = ? ORDER BY created_at, task_id",
                    (TaskStatus.READY.value,),
                ).fetchall()
            else:
                agent = get_agent(agent_id)
                rows = db.execute(
                    "SELECT * FROM tasks WHERE status = ? AND agent_id = ? ORDER BY created_at, task_id",
                    (TaskStatus.READY.value, agent.agent_id),
                ).fetchall()
        return [self._record(row) for row in rows]

"""Per-agent heartbeat health and append-only execution evidence."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ultron.agent_registry import get_agent
from ultron.task_runtime import TaskStore


@dataclass(frozen=True, slots=True)
class Heartbeat:
    agent_id: str
    run_id: str
    status: str
    timestamp: str
    last_successful_task: str | None = None


@dataclass(frozen=True, slots=True)
class RunEvidence:
    task_id: str
    agent_id: str
    attempt: int
    started_at: str
    finished_at: str | None
    outcome: str
    evidence_refs: tuple[str, ...]


def _timestamp(value: datetime | None) -> str:
    current = value or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise ValueError("heartbeat timestamps must be timezone-aware")
    return current.astimezone(timezone.utc).isoformat()


def _db(store: TaskStore) -> sqlite3.Connection:
    db = sqlite3.connect(Path(store.path), timeout=10)
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS agent_heartbeats (
            heartbeat_id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id TEXT NOT NULL,
            run_id TEXT NOT NULL,
            status TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            last_successful_task TEXT
        )
        """
    )
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS run_evidence (
            evidence_id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT NOT NULL,
            agent_id TEXT NOT NULL,
            attempt INTEGER NOT NULL,
            started_at TEXT NOT NULL,
            finished_at TEXT,
            outcome TEXT NOT NULL,
            evidence_refs_json TEXT NOT NULL
        )
        """
    )
    return db


def record_heartbeat(
    store: TaskStore,
    agent_id: str,
    run_id: str,
    status: str,
    last_successful_task: str | None = None,
    now: datetime | None = None,
) -> Heartbeat:
    agent = get_agent(agent_id)
    if not isinstance(run_id, str) or not run_id.strip():
        raise ValueError("run_id must be a non-empty string")
    if not isinstance(status, str) or not status.strip():
        raise ValueError("status must be a non-empty string")
    timestamp = _timestamp(now)
    with _db(store) as db:
        db.execute(
            """
            INSERT INTO agent_heartbeats
            (agent_id, run_id, status, timestamp, last_successful_task)
            VALUES (?, ?, ?, ?, ?)
            """,
            (agent.agent_id, run_id, status, timestamp, last_successful_task),
        )
    return Heartbeat(agent.agent_id, run_id, status, timestamp, last_successful_task)


def get_health(
    store: TaskStore,
    agent_id: str,
    now: datetime | None = None,
    stale_after_seconds: int = 90,
) -> str:
    agent = get_agent(agent_id)
    if type(stale_after_seconds) is not int or stale_after_seconds < 1:
        raise ValueError("stale_after_seconds must be a positive integer")
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise ValueError("health check time must be timezone-aware")
    with _db(store) as db:
        row = db.execute(
            "SELECT timestamp FROM agent_heartbeats WHERE agent_id = ? ORDER BY heartbeat_id DESC LIMIT 1",
            (agent.agent_id,),
        ).fetchone()
    if row is None:
        return "UNKNOWN"
    last_seen = datetime.fromisoformat(row[0])
    age = (current.astimezone(timezone.utc) - last_seen).total_seconds()
    return "ONLINE" if 0 <= age <= stale_after_seconds else "STALE"


def record_run_evidence(store: TaskStore, evidence: RunEvidence) -> None:
    """Append one immutable run record; do not overwrite prior attempts."""
    agent = get_agent(evidence.agent_id)
    if type(evidence.attempt) is not int or evidence.attempt < 1:
        raise ValueError("attempt must be a positive integer")
    refs = list(evidence.evidence_refs)
    with _db(store) as db:
        db.execute(
            """
            INSERT INTO run_evidence
            (task_id, agent_id, attempt, started_at, finished_at, outcome, evidence_refs_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                evidence.task_id, agent.agent_id, evidence.attempt,
                evidence.started_at, evidence.finished_at, evidence.outcome,
                json.dumps(refs, separators=(",", ":")),
            ),
        )


def list_run_evidence(store: TaskStore, task_id: str) -> list[dict[str, Any]]:
    with _db(store) as db:
        rows = db.execute(
            """
            SELECT task_id, agent_id, attempt, started_at, finished_at, outcome, evidence_refs_json
            FROM run_evidence WHERE task_id = ? ORDER BY evidence_id
            """,
            (task_id,),
        ).fetchall()
    return [
        {
            "task_id": row[0], "agent_id": row[1], "attempt": row[2],
            "started_at": row[3], "finished_at": row[4], "outcome": row[5],
            "evidence_refs": json.loads(row[6]),
        }
        for row in rows
    ]

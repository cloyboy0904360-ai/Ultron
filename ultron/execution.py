"""Shared, bounded ULTRON execution layer with durable local task records.

Four runtime workers serve fourteen independently addressable departments.
The SQLite ledger persists on the host volume; ephemeral CI runners are test-only.
AI inference remains opt-in and uses the existing fail-closed free-model adapter.
No tool execution, publishing, messaging, spending or external side effects occur here.
"""
from __future__ import annotations

import json
import sqlite3
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ultron.agent_runtime import AgentTask, get_agent_contract, prepare_agent_task
from ultron.departments import EXPECTED_RUNTIME_AGENTS

VALID_WORKERS = frozenset(EXPECTED_RUNTIME_AGENTS)
TERMINAL_STATUSES = frozenset({"VERIFIED", "BLOCKED", "AWAITING_APPROVAL"})
DEFAULT_MAX_ATTEMPTS = 3


@dataclass(frozen=True)
class StoredTask:
    task_id: str
    department_id: str
    runtime_owner: str
    objective: str
    inputs: dict[str, Any]
    required_evidence: tuple[str, ...]
    status: str
    attempts: int
    max_attempts: int
    output: dict[str, Any] | None


def _encode(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


class ExecutionLedger:
    """SQLite-backed task and append-only event ledger for a persistent host."""

    def __init__(self, database: str | Path):
        self.database = str(database)
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    department_id TEXT NOT NULL,
                    runtime_owner TEXT NOT NULL,
                    objective TEXT NOT NULL,
                    inputs_json TEXT NOT NULL,
                    evidence_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    max_attempts INTEGER NOT NULL,
                    output_json TEXT,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                );
                CREATE INDEX IF NOT EXISTS tasks_dispatch_idx
                    ON tasks(status, runtime_owner, created_at);
                CREATE TABLE IF NOT EXISTS task_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT NOT NULL REFERENCES tasks(task_id),
                    event_type TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    details_json TEXT NOT NULL,
                    created_at REAL NOT NULL
                );
                """
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        return connection

    def _event(
        self,
        connection: sqlite3.Connection,
        task_id: str,
        event_type: str,
        actor: str,
        details: dict[str, Any],
    ) -> None:
        connection.execute(
            "INSERT INTO task_events(task_id,event_type,actor,details_json,created_at) "
            "VALUES(?,?,?,?,?)",
            (task_id, event_type, actor, _encode(details), time.time()),
        )

    def submit(
        self,
        department_id: str,
        objective: str,
        inputs: dict[str, Any] | None = None,
        *,
        required_evidence: list[str] | None = None,
        external_action: bool = False,
        max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    ) -> StoredTask:
        if type(max_attempts) is not int or not 1 <= max_attempts <= 5:
            raise ValueError("max_attempts must be an integer between 1 and 5")
        prepared: AgentTask = prepare_agent_task(
            department_id,
            objective,
            inputs,
            required_evidence,
            external_action=external_action,
        )
        contract = get_agent_contract(department_id)
        task_id = str(uuid.uuid4())
        now = time.time()
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO tasks(task_id,department_id,runtime_owner,objective,inputs_json,"
                "evidence_json,status,attempts,max_attempts,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (
                    task_id,
                    prepared.department_id,
                    contract.runtime_owner,
                    prepared.objective,
                    _encode(prepared.inputs),
                    _encode(list(prepared.required_evidence)),
                    prepared.status,
                    0,
                    max_attempts,
                    now,
                    now,
                ),
            )
            self._event(
                connection,
                task_id,
                "task.submitted",
                department_id,
                {
                    "runtime_owner": contract.runtime_owner,
                    "approval_required": prepared.approval_required,
                },
            )
        return self.get(task_id)

    def get(self, task_id: str) -> StoredTask:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM tasks WHERE task_id=?", (task_id,)
            ).fetchone()
        if row is None:
            raise KeyError("unknown task id")
        return StoredTask(
            task_id=row["task_id"],
            department_id=row["department_id"],
            runtime_owner=row["runtime_owner"],
            objective=row["objective"],
            inputs=json.loads(row["inputs_json"]),
            required_evidence=tuple(json.loads(row["evidence_json"])),
            status=row["status"],
            attempts=row["attempts"],
            max_attempts=row["max_attempts"],
            output=json.loads(row["output_json"]) if row["output_json"] else None,
        )

    def claim(self, task_id: str, worker: str) -> StoredTask:
        worker = worker.upper()
        if worker not in VALID_WORKERS:
            raise ValueError("unknown ULTRON execution worker")
        now = time.time()
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT * FROM tasks WHERE task_id=?", (task_id,)
            ).fetchone()
            if row is None:
                raise KeyError("unknown task id")
            if row["runtime_owner"] != worker:
                raise PermissionError("task is assigned to a different bounded worker")
            if row["status"] == "AWAITING_APPROVAL":
                raise PermissionError("external-action task is held for owner approval")
            if row["status"] not in {"READY", "FAILED"}:
                raise RuntimeError("task is not eligible for execution")
            if row["attempts"] >= row["max_attempts"]:
                raise RuntimeError("task exhausted its bounded retry allowance")
            attempt = row["attempts"] + 1
            connection.execute(
                "UPDATE tasks SET status='RUNNING',attempts=?,updated_at=? "
                "WHERE task_id=?",
                (attempt, now, task_id),
            )
            self._event(
                connection,
                task_id,
                "task.claimed",
                worker,
                {"attempt": attempt, "max_attempts": row["max_attempts"]},
            )
        return self.get(task_id)

    def record_output(
        self, task_id: str, worker: str, output: dict[str, Any]
    ) -> StoredTask:
        task = self.get(task_id)
        if task.runtime_owner != worker.upper():
            raise PermissionError("only the assigned worker may record task output")
        if task.status != "RUNNING":
            raise RuntimeError("only a running task may accept output")
        if not isinstance(output, dict):
            raise TypeError("task output must be a JSON object")
        encoded = _encode(output)
        if len(encoded) > 32000:
            raise ValueError("task output exceeds the 32000-character limit")
        with self._connect() as connection:
            connection.execute(
                "UPDATE tasks SET status='NOT_VERIFIED',output_json=?,updated_at=? "
                "WHERE task_id=?",
                (encoded, time.time(), task_id),
            )
            self._event(
                connection,
                task_id,
                "task.output_recorded",
                worker.upper(),
                {"status": "NOT_VERIFIED"},
            )
        return self.get(task_id)

    def verify(
        self, task_id: str, verifier_department_id: str, evidence: dict[str, Any]
    ) -> StoredTask:
        """Independent Auditor check: every contract evidence item must be present."""
        verifier = get_agent_contract(verifier_department_id)
        task = self.get(task_id)
        if verifier.id != "auditor":
            raise PermissionError("only the independent AUDITOR department may verify work")
        if verifier.id == task.department_id:
            raise PermissionError("a department cannot verify its own work")
        if task.status != "NOT_VERIFIED" or task.output is None:
            raise RuntimeError("task must have recorded output awaiting verification")
        if not isinstance(evidence, dict):
            raise TypeError("verification evidence must be an object")
        missing = [
            item
            for item in task.required_evidence
            if item not in evidence or evidence[item] in (None, "", [], {})
        ]
        verified = not missing
        status = "VERIFIED" if verified else "NOT_VERIFIED"
        details = {
            "verifier": verifier.id,
            "missing_evidence": missing,
            "evidence_keys": sorted(evidence),
        }
        with self._connect() as connection:
            connection.execute(
                "UPDATE tasks SET status=?,updated_at=? WHERE task_id=?",
                (status, time.time(), task_id),
            )
            self._event(
                connection,
                task_id,
                "task.independently_verified" if verified else "task.verification_incomplete",
                verifier.id,
                details,
            )
        return self.get(task_id)

    def fail(self, task_id: str, worker: str, reason: str) -> StoredTask:
        task = self.get(task_id)
        if task.runtime_owner != worker.upper():
            raise PermissionError("only the assigned worker may fail a task")
        if task.status != "RUNNING":
            raise RuntimeError("only a running task may be marked failed")
        safe_reason = str(reason)[:1000]
        with self._connect() as connection:
            connection.execute(
                "UPDATE tasks SET status='FAILED',updated_at=? WHERE task_id=?",
                (time.time(), task_id),
            )
            self._event(
                connection,
                task_id,
                "task.failed",
                worker.upper(),
                {
                    "reason": safe_reason,
                    "retryable": task.attempts < task.max_attempts,
                },
            )
        return self.get(task_id)

    def events(self, task_id: str) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT event_type,actor,details_json,created_at FROM task_events "
                "WHERE task_id=? ORDER BY event_id",
                (task_id,),
            ).fetchall()
        return [
            {
                "event": row["event_type"],
                "actor": row["actor"],
                "details": json.loads(row["details_json"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]


class SharedExecutionLayer:
    """Routes all fourteen departments to the four bounded workers."""

    def __init__(self, ledger: ExecutionLedger):
        self.ledger = ledger

    def route(self, department_id: str) -> str:
        owner = get_agent_contract(department_id).runtime_owner
        if owner not in VALID_WORKERS:
            raise ValueError("department registry references an unknown worker")
        return owner

    def run_ai(
        self,
        task_id: str,
        provider: Callable[..., dict[str, Any]] | None = None,
    ) -> StoredTask:
        """Run opt-in read-only model analysis; the default provider remains fail-closed."""
        task = self.ledger.get(task_id)
        worker = self.route(task.department_id)
        claimed = self.ledger.claim(task_id, worker)
        contract = get_agent_contract(claimed.department_id)
        if provider is None:
            from ultron.ai_adapter import run_analysis

            provider = run_analysis
        prompt = _encode(
            {
                "department": contract.name,
                "mandate": contract.mandate,
                "capabilities": list(contract.capabilities),
                "prohibited_actions": list(contract.prohibited_actions),
                "objective": claimed.objective,
                "inputs": claimed.inputs,
                "required_evidence": list(claimed.required_evidence),
                "instruction": (
                    "Analyse and draft only. Return limitations. "
                    "Do not execute external actions."
                ),
            }
        )
        try:
            result = provider(worker, contract.profile_id, prompt)
            return self.ledger.record_output(task_id, worker, result)
        except Exception as exc:
            self.ledger.fail(task_id, worker, type(exc).__name__ + ": " + str(exc))
            raise

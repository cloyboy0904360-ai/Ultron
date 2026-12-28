"""Shared, bounded ULTRON execution layer with durable task and rolling-pipeline records.

Four runtime workers serve fourteen independently addressable departments.
The SQLite ledger persists on a configured persistent host volume; ephemeral CI
runners are test-only. AI inference is opt-in and fail-closed by default.
No external actions, publishing, messaging, spending or payments are performed.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import sqlite3
import stat
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ultron.agent_runtime import AgentTask, get_agent_contract, prepare_agent_task
from ultron.departments import EXPECTED_RUNTIME_AGENTS

VALID_WORKERS = frozenset(EXPECTED_RUNTIME_AGENTS)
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
    lease_token: str | None


def _encode(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


class ExecutionLedger:
    """SQLite-backed task, event and event-driven pipeline ledger."""

    def __init__(self, database: str | Path):
        self.database = str(database)
        database_path = Path(self.database)
        parent = database_path.parent
        parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if os.name == "posix":
            if parent.is_symlink():
                raise PermissionError("ledger parent directory must not be a symlink")
            parent_mode = stat.S_IMODE(parent.stat().st_mode)
            if parent_mode & 0o077:
                raise PermissionError("ledger parent directory must be private (0700)")
            flags = os.O_CREAT | os.O_RDWR
            if hasattr(os, "O_NOFOLLOW"):
                flags |= os.O_NOFOLLOW
            descriptor = os.open(self.database, flags, 0o600)
            try:
                if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                    raise PermissionError("ledger database must be a regular file")
                os.fchmod(descriptor, 0o600)
            finally:
                os.close(descriptor)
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
                    next_attempt_at REAL NOT NULL DEFAULT 0,
                    lease_expires_at REAL,
                    lease_token TEXT,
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
                CREATE TABLE IF NOT EXISTS pipelines (
                    pipeline_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL UNIQUE,
                    objective TEXT NOT NULL,
                    stages_json TEXT NOT NULL,
                    current_stage_index INTEGER NOT NULL,
                    current_task_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                );
                CREATE INDEX IF NOT EXISTS pipelines_status_idx
                    ON pipelines(status, updated_at);
                """
            )
            columns = {
                row["name"] for row in connection.execute("PRAGMA table_info(tasks)")
            }
            if "next_attempt_at" not in columns:
                connection.execute(
                    "ALTER TABLE tasks ADD COLUMN next_attempt_at REAL NOT NULL DEFAULT 0"
                )
            if "lease_expires_at" not in columns:
                connection.execute("ALTER TABLE tasks ADD COLUMN lease_expires_at REAL")
            if "lease_token" not in columns:
                connection.execute("ALTER TABLE tasks ADD COLUMN lease_token TEXT")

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

    def _insert_task(
        self,
        connection: sqlite3.Connection,
        department_id: str,
        objective: str,
        inputs: dict[str, Any] | None,
        required_evidence: list[str] | None,
        external_action: bool,
        max_attempts: int,
    ) -> str:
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
        return task_id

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
        with self._connect() as connection:
            task_id = self._insert_task(
                connection, department_id, objective, inputs, required_evidence,
                external_action, max_attempts,
            )
        return self.get(task_id)

    def create_pipeline(
        self,
        name: str,
        objective: str,
        stages: list[dict[str, Any]],
        *,
        max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    ) -> dict[str, Any]:
        """Create one independent pipeline and enqueue its first eligible stage."""
        if not isinstance(name, str) or not name.strip():
            raise ValueError("pipeline name must be a non-empty string")
        if not isinstance(objective, str) or not objective.strip():
            raise ValueError("pipeline objective must be a non-empty string")
        if not isinstance(stages, list) or not stages:
            raise ValueError("pipeline must contain at least one stage")
        if type(max_attempts) is not int or not 1 <= max_attempts <= 5:
            raise ValueError("max_attempts must be an integer between 1 and 5")

        normalized: list[dict[str, Any]] = []
        for stage in stages:
            if not isinstance(stage, dict):
                raise TypeError("each pipeline stage must be an object")
            department_id = stage.get("department_id")
            stage_objective = stage.get("objective")
            if not isinstance(department_id, str) or not isinstance(stage_objective, str):
                raise TypeError("each stage requires department_id and objective strings")
            get_agent_contract(department_id)
            inputs = stage.get("inputs", {})
            evidence = stage.get("required_evidence")
            if not isinstance(inputs, dict):
                raise TypeError("stage inputs must be an object")
            if evidence is not None and (
                not isinstance(evidence, list)
                or any(not isinstance(item, str) or not item.strip() for item in evidence)
            ):
                raise ValueError("required_evidence must be a list of non-empty strings")
            external_action = stage.get("external_action", False)
            if type(external_action) is not bool:
                raise TypeError("external_action must be an explicit boolean")
            normalized.append(
                {
                    "department_id": department_id,
                    "objective": stage_objective,
                    "inputs": inputs,
                    "required_evidence": evidence,
                    "external_action": external_action,
                }
            )

        pipeline_id = str(uuid.uuid4())
        now = time.time()
        with self._connect() as connection:
            first = normalized[0]
            first_task_id = self._insert_task(
                connection,
                first["department_id"],
                first["objective"],
                first["inputs"],
                first["required_evidence"],
                first["external_action"],
                max_attempts,
            )
            connection.execute(
                "INSERT INTO pipelines(pipeline_id,name,objective,stages_json,"
                "current_stage_index,current_task_id,status,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (
                    pipeline_id, name.strip(), objective.strip(), _encode(normalized),
                    0, first_task_id,
                    "AWAITING_APPROVAL" if first["external_action"] else "RUNNING",
                    now, now,
                ),
            )
            self._event(
                connection, first_task_id, "pipeline.started", "ULTRON",
                {"pipeline_id": pipeline_id, "pipeline_name": name.strip(), "stage_index": 0},
            )
        return self.get_pipeline(pipeline_id)

    def get_pipeline(self, pipeline_id: str) -> dict[str, Any]:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM pipelines WHERE pipeline_id=?", (pipeline_id,)
            ).fetchone()
        if row is None:
            raise KeyError("unknown pipeline id")
        return {
            "pipeline_id": row["pipeline_id"],
            "name": row["name"],
            "objective": row["objective"],
            "stages": json.loads(row["stages_json"]),
            "current_stage_index": row["current_stage_index"],
            "current_task_id": row["current_task_id"],
            "status": row["status"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def list_pipelines(self) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT pipeline_id FROM pipelines ORDER BY created_at"
            ).fetchall()
        return [self.get_pipeline(row["pipeline_id"]) for row in rows]

    def approve_task(
        self,
        task_id: str,
        *,
        approver_id: str,
        approval_reference: str,
        signature: str,
    ) -> StoredTask:
        """Resume an approval-held task only with a trusted HMAC approval receipt.

        The signing secret must be held only by the trusted owner-approval service,
        never by ordinary workers or repository code.
        """
        approver = approver_id.strip() if isinstance(approver_id, str) else ""
        reference = approval_reference.strip() if isinstance(approval_reference, str) else ""
        if not approver or not reference:
            raise ValueError("approver_id and approval_reference are required")
        secret = os.environ.get("ULTRON_APPROVAL_HMAC_SECRET", "")
        if len(secret.encode("utf-8")) < 32:
            raise RuntimeError("trusted approval signing secret is not configured")
        if not isinstance(signature, str) or len(signature) != 64:
            raise PermissionError("approval signature is invalid")
        message = f"{task_id}\\n{approver}\\n{reference}".encode()
        expected = hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            raise PermissionError("approval receipt signature is invalid")

        now = time.time()
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT status FROM tasks WHERE task_id=?", (task_id,)
            ).fetchone()
            if row is None:
                raise KeyError("unknown task id")
            if row["status"] != "AWAITING_APPROVAL":
                raise RuntimeError("only an approval-held task may be approved")
            updated = connection.execute(
                "UPDATE tasks SET status='READY',updated_at=? "
                "WHERE task_id=? AND status='AWAITING_APPROVAL'",
                (now, task_id),
            )
            if updated.rowcount != 1:
                raise RuntimeError("task approval state changed; reload before retrying")
            pipeline = connection.execute(
                "UPDATE pipelines SET status='RUNNING',updated_at=? "
                "WHERE current_task_id=? AND status='AWAITING_APPROVAL'",
                (now, task_id),
            )
            self._event(
                connection, task_id, "task.approved", approver,
                {"approval_reference": reference, "pipeline_resumed": pipeline.rowcount == 1},
            )
        return self.get(task_id)

    def _advance_verified_pipeline(
        self, connection: sqlite3.Connection, task_id: str
    ) -> None:
        """Atomically enqueue the next stage when this task is the active pipeline stage."""
        row = connection.execute(
            "SELECT * FROM pipelines WHERE current_task_id=? AND status='RUNNING'",
            (task_id,),
        ).fetchone()
        if row is None:
            return
        stages = json.loads(row["stages_json"])
        next_index = row["current_stage_index"] + 1
        if next_index >= len(stages):
            connection.execute(
                "UPDATE pipelines SET status='COMPLETED',updated_at=? WHERE pipeline_id=?",
                (time.time(), row["pipeline_id"]),
            )
            self._event(
                connection, task_id, "pipeline.completed", "ULTRON",
                {"pipeline_id": row["pipeline_id"]},
            )
            return

        stage = stages[next_index]
        current_task = connection.execute(
            "SELECT max_attempts FROM tasks WHERE task_id=?", (task_id,)
        ).fetchone()
        max_attempts = current_task["max_attempts"] if current_task else DEFAULT_MAX_ATTEMPTS
        next_task_id = self._insert_task(
            connection,
            stage["department_id"],
            stage["objective"],
            stage["inputs"],
            stage["required_evidence"],
            stage["external_action"],
            max_attempts,
        )
        next_status = "AWAITING_APPROVAL" if stage["external_action"] else "RUNNING"
        connection.execute(
            "UPDATE pipelines SET current_stage_index=?,current_task_id=?,status=?,updated_at=? "
            "WHERE pipeline_id=? AND current_task_id=?",
            (
                next_index, next_task_id, next_status, time.time(),
                row["pipeline_id"], task_id,
            ),
        )
        self._event(
            connection, task_id, "pipeline.stage_triggered", "ULTRON",
            {
                "pipeline_id": row["pipeline_id"],
                "next_stage_index": next_index,
                "next_task_id": next_task_id,
            },
        )
        self._event(
            connection, next_task_id, "pipeline.stage_started", "ULTRON",
            {"pipeline_id": row["pipeline_id"], "stage_index": next_index},
        )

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
            lease_token=row["lease_token"],
        )


    def recover_expired_leases(self, worker: str | None = None) -> int:
        """Move abandoned RUNNING tasks to FAILED with the same bounded retry policy."""
        normalized_worker = worker.upper() if worker is not None else None
        if normalized_worker is not None and normalized_worker not in VALID_WORKERS:
            raise ValueError("unknown ULTRON execution worker")
        now = time.time()
        recovered = 0
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            query = (
                "SELECT task_id,runtime_owner,attempts,max_attempts FROM tasks "
                "WHERE status='RUNNING' AND lease_expires_at IS NOT NULL "
                "AND lease_expires_at <= ?"
            )
            params: tuple[Any, ...] = (now,)
            if normalized_worker is not None:
                query += " AND runtime_owner=?"
                params += (normalized_worker,)
            rows = connection.execute(query, params).fetchall()
            for row in rows:
                retryable = row["attempts"] < row["max_attempts"]
                retry_after = min(30 * (2 ** max(row["attempts"] - 1, 0)), 900) if retryable else 0
                updated = connection.execute(
                    "UPDATE tasks SET status='FAILED',lease_expires_at=NULL,lease_token=NULL,"
                    "next_attempt_at=?,updated_at=? WHERE task_id=? AND status='RUNNING' "
                    "AND lease_expires_at <= ?",
                    (now + retry_after, now, row["task_id"], now),
                )
                if updated.rowcount:
                    recovered += 1
                    self._event(
                        connection, row["task_id"], "task.lease_expired", "ULTRON",
                        {
                            "runtime_owner": row["runtime_owner"],
                            "retryable": retryable,
                            "retry_after_seconds": retry_after,
                        },
                    )
        return recovered

    def next_ready_task(self, worker: str) -> StoredTask | None:
        """Return the oldest eligible task assigned to one existing runtime worker."""
        worker = worker.upper()
        if worker not in VALID_WORKERS:
            raise ValueError("unknown ULTRON execution worker")
        self.recover_expired_leases(worker)
        with self._connect() as connection:
            row = connection.execute(
                "SELECT task_id FROM tasks WHERE runtime_owner=? "
                "AND status IN ('READY','FAILED') AND attempts < max_attempts "
                "AND next_attempt_at <= ? "
                "ORDER BY created_at, task_id LIMIT 1",
                (worker, time.time()),
            ).fetchone()
        return self.get(row["task_id"]) if row else None

    def peek_next_ready_task(self, worker: str) -> StoredTask | None:
        """Read the next eligible task without recovering leases or mutating state."""
        worker = worker.upper()
        if worker not in VALID_WORKERS:
            raise ValueError("unknown ULTRON execution worker")
        with self._connect() as connection:
            row = connection.execute(
                "SELECT task_id FROM tasks WHERE runtime_owner=? "
                "AND status IN ('READY','FAILED') AND attempts < max_attempts "
                "AND next_attempt_at <= ? "
                "ORDER BY created_at, task_id LIMIT 1",
                (worker, time.time()),
            ).fetchone()
        return self.get(row["task_id"]) if row else None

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
            if row["next_attempt_at"] > now:
                raise RuntimeError("task retry backoff has not elapsed")
            attempt = row["attempts"] + 1
            lease_token = str(uuid.uuid4())
            connection.execute(
                "UPDATE tasks SET status='RUNNING',attempts=?,lease_expires_at=?,lease_token=?,updated_at=? "
                "WHERE task_id=? AND status IN ('READY','FAILED')",
                (attempt, now + 300, lease_token, now, task_id),
            )
            self._event(
                connection, task_id, "task.claimed", worker,
                {"attempt": attempt, "max_attempts": row["max_attempts"]},
            )
        return self.get(task_id)

    def record_output(
        self, task_id: str, worker: str, output: dict[str, Any], *, lease_token: str
    ) -> StoredTask:
        if not isinstance(output, dict):
            raise TypeError("task output must be a JSON object")
        encoded = _encode(output)
        if len(encoded) > 32000:
            raise ValueError("task output exceeds the 32000-character limit")
        normalized_worker = worker.upper()
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT runtime_owner,status,lease_token,lease_expires_at FROM tasks WHERE task_id=?", (task_id,)
            ).fetchone()
            if row is None:
                raise KeyError("unknown task id")
            if row["runtime_owner"] != normalized_worker:
                raise PermissionError("only the assigned worker may record task output")
            if row["status"] != "RUNNING":
                raise RuntimeError("only a running task may accept output")
            now = time.time()
            if not lease_token or row["lease_token"] != lease_token:
                raise PermissionError("lease token does not match the current task lease")
            if row["lease_expires_at"] is None or row["lease_expires_at"] <= now:
                raise RuntimeError("task lease has expired")
            updated = connection.execute(
                "UPDATE tasks SET status='NOT_VERIFIED',output_json=?,"
                "lease_expires_at=NULL,lease_token=NULL,updated_at=? "
                "WHERE task_id=? AND status='RUNNING' AND lease_token=? AND lease_expires_at>?",
                (encoded, now, task_id, lease_token, now),
            )
            if updated.rowcount != 1:
                raise RuntimeError("task state changed; reload before recording output")
            self._event(
                connection, task_id, "task.output_recorded", normalized_worker,
                {"status": "NOT_VERIFIED"},
            )
        return self.get(task_id)

    def verify(
        self,
        task_id: str,
        verifier_department_id: str,
        evidence: dict[str, Any],
        *,
        signature: str,
    ) -> StoredTask:
        """Verify evidence using a receipt signed by the separately trusted auditor service."""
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
        secret = os.environ.get("ULTRON_AUDITOR_HMAC_SECRET", "")
        if len(secret.encode("utf-8")) < 32:
            raise RuntimeError("trusted auditor signing secret is not configured")
        evidence_digest = hashlib.sha256(_encode(evidence).encode("utf-8")).hexdigest()
        message = f"{task_id}\\nauditor\\n{evidence_digest}".encode()
        expected_signature = hmac.new(
            secret.encode("utf-8"), message, hashlib.sha256
        ).hexdigest()
        if not isinstance(signature, str) or not hmac.compare_digest(
            signature, expected_signature
        ):
            raise PermissionError("auditor verification signature is invalid")
        missing = [
            item for item in task.required_evidence
            if item not in evidence or evidence[item] in (None, "", [], {})
        ]
        verified = not missing
        status = "VERIFIED" if verified else "NOT_VERIFIED"
        details = {
            "verifier": verifier.id,
            "missing_evidence": missing,
            "evidence_keys": sorted(evidence),
            "evidence_sha256": evidence_digest,
        }
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            current = connection.execute(
                "SELECT status FROM tasks WHERE task_id=?", (task_id,)
            ).fetchone()
            if current is None or current["status"] != "NOT_VERIFIED":
                raise RuntimeError("task verification state changed; reload before retrying")
            connection.execute(
                "UPDATE tasks SET status=?,updated_at=? WHERE task_id=?",
                (status, time.time(), task_id),
            )
            self._event(
                connection, task_id,
                "task.independently_verified" if verified else "task.verification_incomplete",
                verifier.id, details,
            )
            if verified:
                self._advance_verified_pipeline(connection, task_id)
        return self.get(task_id)

    def fail(self, task_id: str, worker: str, reason: str, *, lease_token: str) -> StoredTask:
        """Atomically fail a running task and schedule bounded exponential retry backoff."""
        normalized_worker = worker.upper()
        # Raw diagnostics may contain credentials, PII or untrusted external text.
        # Keep only a fixed failure code in the append-only audit event.
        now = time.time()
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT runtime_owner,status,attempts,max_attempts,lease_token,lease_expires_at FROM tasks WHERE task_id=?",
                (task_id,),
            ).fetchone()
            if row is None:
                raise KeyError("unknown task id")
            if row["runtime_owner"] != normalized_worker:
                raise PermissionError("only the assigned worker may fail a task")
            if row["status"] != "RUNNING":
                raise RuntimeError("only a running task may be marked failed")
            if not lease_token or row["lease_token"] != lease_token:
                raise PermissionError("lease token does not match the current task lease")
            if row["lease_expires_at"] is None or row["lease_expires_at"] <= now:
                raise RuntimeError("task lease has expired")
            retryable = row["attempts"] < row["max_attempts"]
            retry_after = min(30 * (2 ** max(row["attempts"] - 1, 0)), 900) if retryable else 0
            updated = connection.execute(
                "UPDATE tasks SET status='FAILED',next_attempt_at=?,"
                "lease_expires_at=NULL,lease_token=NULL,updated_at=? "
                "WHERE task_id=? AND status='RUNNING' AND lease_token=? AND lease_expires_at>?",
                (now + retry_after, now, task_id, lease_token, now),
            )
            if updated.rowcount != 1:
                raise RuntimeError("task state changed; reload before recording failure")
            self._event(
                connection, task_id, "task.failed", normalized_worker,
                {
                    "failure_code": "worker_execution_failed",
                    "retryable": retryable,
                    "retry_after_seconds": retry_after,
                },
            )
        return self.get(task_id)

    def health_check(self) -> dict[str, Any]:
        """Return a read-only health summary without recovering or claiming tasks."""
        now = time.time()
        with self._connect() as connection:
            integrity_rows = connection.execute("PRAGMA integrity_check").fetchall()
            integrity = [row[0] for row in integrity_rows]
            foreign_key_errors = connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()
            task_counts = {
                row["status"]: row["count"]
                for row in connection.execute(
                    "SELECT status,COUNT(*) AS count FROM tasks GROUP BY status"
                ).fetchall()
            }
            pipeline_counts = {
                row["status"]: row["count"]
                for row in connection.execute(
                    "SELECT status,COUNT(*) AS count FROM pipelines GROUP BY status"
                ).fetchall()
            }
            expired_leases = connection.execute(
                "SELECT COUNT(*) FROM tasks WHERE status='RUNNING' "
                "AND lease_expires_at IS NOT NULL AND lease_expires_at<=?",
                (now,),
            ).fetchone()[0]
            exhausted_tasks = connection.execute(
                "SELECT COUNT(*) FROM tasks WHERE status='FAILED' "
                "AND attempts>=max_attempts"
            ).fetchone()[0]

        approval_configured = len(
            os.environ.get("ULTRON_APPROVAL_HMAC_SECRET", "").encode()
        ) >= 32
        auditor_configured = len(
            os.environ.get("ULTRON_AUDITOR_HMAC_SECRET", "").encode()
        ) >= 32
        issues: list[str] = []
        if integrity != ["ok"]:
            issues.append("sqlite_integrity_check_failed")
        if foreign_key_errors:
            issues.append("sqlite_foreign_key_check_failed")
        if expired_leases:
            issues.append("expired_leases_present")
        if exhausted_tasks:
            issues.append("retry_budget_exhausted")
        if not approval_configured:
            issues.append("owner_approval_service_not_configured")
        if not auditor_configured:
            issues.append("auditor_service_not_configured")

        return {
            "status": "HEALTHY" if not issues else "DEGRADED",
            "issues": issues,
            "integrity_check": integrity,
            "foreign_key_violations": len(foreign_key_errors),
            "task_counts": task_counts,
            "pipeline_counts": pipeline_counts,
            "expired_leases": expired_leases,
            "exhausted_tasks": exhausted_tasks,
            "approval_service_configured": approval_configured,
            "auditor_service_configured": auditor_configured,
            "checked_at": now,
        }

    def events(self, task_id: str) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT event_type,actor,details_json,created_at FROM task_events "
                "WHERE task_id=? ORDER BY event_id", (task_id,),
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
    """Routes all fourteen departments to the four existing bounded workers."""

    def __init__(self, ledger: ExecutionLedger):
        self.ledger = ledger

    def route(self, department_id: str) -> str:
        owner = get_agent_contract(department_id).runtime_owner
        if owner not in VALID_WORKERS:
            raise ValueError("department registry references an unknown runtime worker")
        return owner

    def run_next(
        self,
        worker: str,
        provider: Callable[..., dict[str, Any]] | None = None,
    ) -> StoredTask | None:
        """Let an existing bounded worker process its next eligible ledger task."""
        task = self.ledger.next_ready_task(worker)
        if task is None:
            return None
        return self.run_ai(task.task_id, provider=provider)

    def run_ai(
        self,
        task_id: str,
        provider: Callable[..., dict[str, Any]] | None = None,
    ) -> StoredTask:
        """Run opt-in read-only model analysis through the existing worker assignment."""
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
                "instruction": "Analyse and draft only. Return limitations. Do not execute external actions.",
            }
        )
        try:
            result = provider(worker, contract.profile_id, prompt)
            return self.ledger.record_output(task_id, worker, result, lease_token=claimed.lease_token)
        except Exception as exc:
            self.ledger.fail(task_id, worker, type(exc).__name__ + ": " + str(exc), lease_token=claimed.lease_token)
            raise

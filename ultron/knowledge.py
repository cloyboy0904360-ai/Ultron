"""Versioned, non-sensitive handover records backed by GitHub issue comments."""
from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from typing import Any

from ultron.agents import AGENT_OPERATIONS

MARKER_PREFIX = "<!-- ULTRON_KNOWLEDGE "
MARKER_SUFFIX = " -->"


class KnowledgeStore:
    """Append and read structured handover records on a designated GitHub issue."""

    def __init__(self, queue: Any):
        self.queue = queue

    @staticmethod
    def _validate_payload(payload: dict[str, Any]) -> None:
        allowed = {"source_issue", "operation", "status", "run_id"}
        if set(payload) != allowed:
            raise ValueError("payload fields must be exactly source_issue, operation, status and run_id")
        if type(payload["source_issue"]) is not int or payload["source_issue"] < 1:
            raise ValueError("source_issue must be a positive issue number")
        allowed_operations = {
            operation
            for agent_operations in AGENT_OPERATIONS.values()
            for operation in agent_operations
        }
        if payload["operation"] != "heartbeat" and payload["operation"] not in allowed_operations:
            raise ValueError("operation must be registered in the ULTRON allowlist")
        if payload["status"] not in {"COMPLETED", "BLOCKED", "FAILED"}:
            raise ValueError("status must be a known worker result")
        try:
            uuid.UUID(payload["run_id"])
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError("run_id must be a UUID") from exc

    def append(self, issue_number: int, agent: str, kind: str, payload: dict[str, Any]) -> dict[str, Any]:
        normalized_agent = agent.upper()
        if type(issue_number) is not int or issue_number < 1:
            raise ValueError("issue_number must be a positive issue number")
        if normalized_agent not in AGENT_OPERATIONS:
            raise ValueError(f"unknown agent: {normalized_agent}")
        if not isinstance(kind, str) or not kind.strip():
            raise ValueError("kind must be a non-empty string")
        if not isinstance(payload, dict):
            raise TypeError("payload must be an object")
        self._validate_payload(payload)

        record = {
            "schema_version": 1,
            "record_id": str(uuid.uuid4()),
            "agent": normalized_agent,
            "kind": kind,
            "created_at": datetime.now(tz=UTC).isoformat(),
            "payload": payload,
        }
        encoded = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
        self.queue.add_comment(issue_number, f"{MARKER_PREFIX}{encoded}{MARKER_SUFFIX}")
        return record

    def read(self, issue_number: int, kind: str | None = None) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        trusted_associations = {"OWNER", "COLLABORATOR", "MEMBER"}
        for comment in self.queue.comments(issue_number):
            user = comment.get("user") or {}
            if user.get("login") != "github-actions[bot]" and comment.get("author_association") not in trusted_associations:
                continue
            body = comment.get("body", "")
            for line in body.splitlines():
                if not line.startswith(MARKER_PREFIX) or not line.endswith(MARKER_SUFFIX):
                    continue
                encoded = line[len(MARKER_PREFIX):-len(MARKER_SUFFIX)]
                try:
                    record = json.loads(encoded)
                except json.JSONDecodeError:
                    continue
                if not isinstance(record, dict) or record.get("schema_version") != 1:
                    continue
                if record.get("agent") not in AGENT_OPERATIONS:
                    continue
                if not isinstance(record.get("kind"), str) or not isinstance(record.get("payload"), dict):
                    continue
                try:
                    uuid.UUID(record.get("record_id", ""))
                    self._validate_payload(record["payload"])
                except (ValueError, TypeError):
                    continue
                if kind is None or record["kind"] == kind:
                    records.append(record)
        return records

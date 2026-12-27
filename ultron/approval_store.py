"""GitHub Issues-backed synthetic approvals and hash-chained audit events."""
from __future__ import annotations

import hashlib
import json
import os
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from ultron.authority import OWNER_APPROVAL_ACTIONS, Approval, canonical_payload_hash
from ultron.github_queue import GitHubQueue

REQUEST_PREFIX = "<!-- ULTRON_APPROVAL_REQUEST "
GRANT_PREFIX = "<!-- ULTRON_APPROVAL_GRANTED "
AUDIT_PREFIX = "<!-- ULTRON_AUDIT "


def _marker(comment: dict[str, Any], prefix: str) -> dict[str, Any] | None:
    for line in str(comment.get("body", "")).splitlines():
        if line.startswith(prefix) and line.endswith(" -->"):
            try:
                value = json.loads(line[len(prefix):-4].strip())
            except (json.JSONDecodeError, TypeError):
                return None
            return value if isinstance(value, dict) else None
    return None


def _canonical(value: dict[str, Any]) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


class GitHubApprovalStore:
    """Synthetic approval ledger on a task Issue.

    The repository is public, so this store never copies payload values into
    comments. Live contracts and financial actions are blocked by the worker
    until a private task and approval store exists.
    """
    def __init__(self, queue: GitHubQueue, owner_login: str | None = None):
        self.queue = queue
        self.owner_login = (
            owner_login if owner_login is not None
            else os.environ.get("ULTRON_OWNER_GITHUB_LOGIN", "")
        ).strip().lower()

    def request_approval(self, issue_number: int, *, action: str,
                         payload: dict[str, Any], requested_by: str,
                         ttl_hours: int = 24) -> dict[str, Any]:
        if action not in OWNER_APPROVAL_ACTIONS:
            raise ValueError("only owner-restricted actions can request approval")
        if not requested_by.strip() or not 1 <= ttl_hours <= 168:
            raise ValueError("requester and an expiry between 1 and 168 hours are required")
        if len(_canonical(payload).encode("utf-8")) > 10000:
            raise ValueError("approval payload exceeds the 10 KB hash limit")

        digest = canonical_payload_hash(payload)
        comments = self.queue.comments(issue_number)
        audit = self._verified_audit_records(issue_number)
        consumed_ids = {
            event.get("details", {}).get("approval_id") for event in audit
            if event.get("event") == "approval.consumed"
        }
        requested = {
            event.get("details", {}).get("approval_id"): event.get("details", {})
            for event in audit if event.get("event") == "approval.requested"
        }
        for comment in comments:
            request = _marker(comment, REQUEST_PREFIX)
            audited = requested.get(request.get("approval_id")) if request else None
            if (not request or not audited or request.get("approval_id") in consumed_ids
                    or request.get("action") != action
                    or request.get("payload_sha256") != digest
                    or audited.get("action") != action
                    or audited.get("payload_sha256") != digest
                    or audited.get("created_at") != request.get("created_at")
                    or audited.get("expires_at") != request.get("expires_at")):
                continue
            if datetime.fromisoformat(request["expires_at"]) > datetime.now(UTC):
                if self.workflow_state(issue_number) != "AWAITING_APPROVAL":
                    self.set_state(issue_number, "AWAITING_APPROVAL", actor=requested_by,
                                   details={"approval_id": request["approval_id"]})
                return request

        now = datetime.now(UTC)
        request = {
            "approval_id": str(uuid.uuid4()), "action": action,
            "payload_sha256": digest, "requested_by": requested_by,
            "created_at": now.isoformat(),
            "expires_at": (now + timedelta(hours=ttl_hours)).isoformat(),
        }
        self.queue.add_comment(
            issue_number,
            f"{REQUEST_PREFIX}{_canonical(request)} -->\n"
            f"**ULTRON synthetic approval required**\n\n"
            f"Action: `{action}`\n\n"
            f"Payload SHA-256: `{digest}`\n\n"
            "The exact payload is not copied into this approval record. This repository is public "
            "and this path is for synthetic tests only. Do not put real customer, contract, legal "
            "or payment data in Issues.\n\n"
            "To approve this synthetic test, the configured owner must comment exactly:\n"
            f"`<!-- ULTRON_APPROVAL_GRANTED {{\"approval_id\":\"{request['approval_id']}\"}} -->`\n"
            f"Expires: {request['expires_at']}",
        )
        self.append_audit(
            issue_number, event="approval.requested", actor=requested_by,
            workflow_id=str(issue_number),
            details={"approval_id": request["approval_id"], "action": action,
                     "payload_sha256": digest, "created_at": request["created_at"],
                     "expires_at": request["expires_at"]},
        )
        self.set_state(issue_number, "AWAITING_APPROVAL", actor=requested_by,
                       details={"approval_id": request["approval_id"]})
        return request

    def resolve_approval(self, issue_number: int, *, action: str,
                         payload: dict[str, Any]) -> Approval | None:
        if not self.owner_login:
            return None
        digest = canonical_payload_hash(payload)
        comments = self.queue.comments(issue_number)
        audit = self._verified_audit_records(issue_number)
        consumed_ids = {
            event.get("details", {}).get("approval_id") for event in audit
            if event.get("event") == "approval.consumed"
        }
        requested = {
            event.get("details", {}).get("approval_id"): event.get("details", {})
            for event in audit if event.get("event") == "approval.requested"
        }
        requests = [_marker(comment, REQUEST_PREFIX) for comment in comments]
        for request in reversed(requests):
            audited = requested.get(request.get("approval_id")) if request else None
            if (not request or not audited or request.get("approval_id") in consumed_ids
                    or request.get("action") != action
                    or request.get("payload_sha256") != digest
                    or audited.get("action") != action
                    or audited.get("payload_sha256") != digest
                    or audited.get("created_at") != request.get("created_at")
                    or audited.get("expires_at") != request.get("expires_at")):
                continue
            expiry = datetime.fromisoformat(request["expires_at"])
            created = datetime.fromisoformat(request["created_at"])
            if expiry.tzinfo is None or created.tzinfo is None or datetime.now(UTC) >= expiry:
                continue
            for comment in reversed(comments):
                grant = _marker(comment, GRANT_PREFIX)
                user = comment.get("user") or {}
                login = str(user.get("login", "")).lower()
                if not grant or grant.get("approval_id") != request["approval_id"] or login != self.owner_login:
                    continue
                approved_at = comment.get("created_at") or datetime.now(UTC).isoformat()
                approved_time = datetime.fromisoformat(approved_at)
                if approved_time.tzinfo is None or approved_time < created or approved_time >= expiry:
                    continue
                return Approval(
                    approval_id=request["approval_id"], action=action,
                    payload_sha256=digest, approved_by=login,
                    approved_at=approved_at, expires_at=request["expires_at"],
                )
        return None

    def consume_approval(self, issue_number: int, approval: Approval, *,
                         actor: str, run_id: str) -> None:
        audit = self._verified_audit_records(issue_number)
        if any(event.get("event") == "approval.consumed"
               and event.get("details", {}).get("approval_id") == approval.approval_id
               for event in audit):
            raise ValueError("owner approval has already been consumed")
        self.append_audit(
            issue_number, event="approval.consumed", actor=actor,
            workflow_id=str(issue_number),
            details={"approval_id": approval.approval_id, "run_id": run_id},
        )

    def workflow_state(self, issue_number: int) -> str | None:
        states = [
            event.get("details", {}).get("state")
            for event in self._verified_audit_records(issue_number)
            if event.get("event") == "workflow.state_changed"
        ]
        return states[-1] if states else None

    def set_state(self, issue_number: int, state: str, *, actor: str,
                  details: dict[str, Any] | None = None) -> None:
        self.append_audit(
            issue_number, event="workflow.state_changed", actor=actor,
            workflow_id=str(issue_number),
            details={"state": state, **(details or {})},
        )

    def _verified_audit_records(self, issue_number: int) -> list[dict[str, Any]]:
        comments = self.queue.comments(issue_number)
        records: list[dict[str, Any]] = []
        previous = "0" * 64
        audit_comments = [item for item in comments if _marker(item, AUDIT_PREFIX)]
        for line_number, comment in enumerate(audit_comments, 1):
            record = _marker(comment, AUDIT_PREFIX)
            supplied = record.pop("event_hash", None)
            if record.get("previous_hash") != previous:
                raise ValueError(f"GitHub audit chain broken at event {line_number}")
            expected = hashlib.sha256(_canonical(record).encode("utf-8")).hexdigest()
            if supplied != expected:
                raise ValueError(f"GitHub audit event tampered at event {line_number}")
            record["event_hash"] = supplied
            records.append(record)
            previous = supplied
        return records

    def append_audit(self, issue_number: int, *, event: str, actor: str,
                     workflow_id: str, details: dict[str, Any]) -> dict[str, Any]:
        records = self._verified_audit_records(issue_number)
        previous = records[-1]["event_hash"] if records else "0" * 64
        record = {
            "event_id": str(uuid.uuid4()), "occurred_at": datetime.now(UTC).isoformat(),
            "event": event, "actor": actor, "workflow_id": workflow_id,
            "details": details, "previous_hash": previous,
        }
        record["event_hash"] = hashlib.sha256(_canonical(record).encode("utf-8")).hexdigest()
        self.queue.add_comment(issue_number, f"{AUDIT_PREFIX}{_canonical(record)} -->")
        return record

"""GitHub Issues-backed owner approvals and tamper-evident workflow audit."""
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
STATE_PREFIX = "<!-- ULTRON_STATE "
CONSUMED_PREFIX = "<!-- ULTRON_APPROVAL_CONSUMED "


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
    """Approval and audit events stored on the task's GitHub Issue.

    Owner identity comes from ULTRON_OWNER_GITHUB_LOGIN and must match the
    authenticated GitHub comment author. Agents cannot grant approvals.
    """
    def __init__(self, queue: GitHubQueue, owner_login: str | None = None):
        self.queue = queue
        self.owner_login = (owner_login if owner_login is not None else
                            os.environ.get("ULTRON_OWNER_GITHUB_LOGIN", "")).strip().lower()

    def request_approval(self, issue_number: int, *, action: str,
                         payload: dict[str, Any], requested_by: str,
                         ttl_hours: int = 24) -> dict[str, Any]:
        if action not in OWNER_APPROVAL_ACTIONS:
            raise ValueError("only owner-restricted actions can request approval")
        if not requested_by.strip() or not 1 <= ttl_hours <= 168:
            raise ValueError("requester and an expiry between 1 and 168 hours are required")
        if len(_canonical(payload).encode("utf-8")) > 10000:
            raise ValueError("approval payload exceeds the 10 KB audit limit")
        digest = canonical_payload_hash(payload)
        comments = self.queue.comments(issue_number)
        consumed_ids = {
            item.get("approval_id") for comment in comments
            if (item := _marker(comment, CONSUMED_PREFIX))
        }
        for comment in comments:
            request = _marker(comment, REQUEST_PREFIX)
            if (not request or request.get("approval_id") in consumed_ids
                    or request.get("action") != action
                    or request.get("payload_sha256") != digest):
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
            f"**ULTRON approval required**\n\n"
            f"Action: `{action}`\n\n"
            f"Payload SHA-256: `{digest}`\n\n"
            f"The exact payload is not copied into this approval record. This repository is public and this path is for synthetic tests only. Do not put real customer, contract, legal or payment data in Issues.\n\n"
            f"To approve this synthetic test, the configured owner must comment exactly:\n"
            f"`<!-- ULTRON_APPROVAL_GRANTED {{\"approval_id\":\"{request['approval_id']}\"}} -->`\n"
            f"Expires: {request['expires_at']}",
        )
        self.append_audit(issue_number, event="approval.requested", actor=requested_by,
                          workflow_id=str(issue_number),
                          details={"approval_id": request["approval_id"], "action": action,
                                   "payload_sha256": digest})
        self.set_state(issue_number, "AWAITING_APPROVAL", actor=requested_by,
                       details={"approval_id": request["approval_id"]})
        return request

    def resolve_approval(self, issue_number: int, *, action: str,
                         payload: dict[str, Any]) -> Approval | None:
        if not self.owner_login:
            return None
        digest = canonical_payload_hash(payload)
        comments = self.queue.comments(issue_number)
        requests = [
            _marker(comment, REQUEST_PREFIX) for comment in comments
        ]
        requests = [item for item in requests if item and item.get("action") == action
                    and item.get("payload_sha256") == digest]
        consumed_ids = {
            item.get("approval_id") for comment in comments
            if (item := _marker(comment, CONSUMED_PREFIX))
        }
        for request in reversed(requests):
            if request.get("approval_id") in consumed_ids:
                continue
            expiry = datetime.fromisoformat(request["expires_at"])
            if expiry.tzinfo is None or datetime.now(UTC) >= expiry:
                continue
            for comment in reversed(comments):
                grant = _marker(comment, GRANT_PREFIX)
                user = comment.get("user") or {}
                login = str(user.get("login", "")).lower()
                if (grant and grant.get("approval_id") == request.get("approval_id")
                        and login == self.owner_login):
                    approved_at = comment.get("created_at") or datetime.now(UTC).isoformat()
                    return Approval(
                        approval_id=request["approval_id"], action=action,
                        payload_sha256=digest, approved_by=login,
                        approved_at=approved_at, expires_at=request["expires_at"],
                    )
        return None

    def consume_approval(self, issue_number: int, approval: Approval, *,
                         actor: str, run_id: str) -> None:
        comments = self.queue.comments(issue_number)
        for comment in comments:
            consumed = _marker(comment, CONSUMED_PREFIX)
            if consumed and consumed.get("approval_id") == approval.approval_id:
                raise ValueError("owner approval has already been consumed")
        self.queue.add_comment(
            issue_number,
            f"{CONSUMED_PREFIX}{_canonical({'approval_id': approval.approval_id, 'actor': actor, 'run_id': run_id, 'at': datetime.now(UTC).isoformat()})} -->",
        )
        self.append_audit(
            issue_number, event="approval.consumed", actor=actor,
            workflow_id=str(issue_number),
            details={"approval_id": approval.approval_id, "run_id": run_id},
        )

    def workflow_state(self, issue_number: int) -> str | None:
        states = [_marker(comment, STATE_PREFIX) for comment in self.queue.comments(issue_number)]
        states = [item for item in states if item and isinstance(item.get("state"), str)]
        return states[-1]["state"] if states else None

    def set_state(self, issue_number: int, state: str, *, actor: str,
                  details: dict[str, Any] | None = None) -> None:
        self.append_audit(issue_number, event="workflow.state_changed", actor=actor,
                          workflow_id=str(issue_number),
                          details={"state": state, **(details or {})})
        self.queue.add_comment(
            issue_number,
            f"{STATE_PREFIX}{_canonical({'state': state, 'actor': actor, 'at': datetime.now(UTC).isoformat(), 'details': details or {}})} -->",
        )

    def append_audit(self, issue_number: int, *, event: str, actor: str,
                     workflow_id: str, details: dict[str, Any]) -> dict[str, Any]:
        comments = self.queue.comments(issue_number)
        previous = "0" * 64
        for line_number, comment in enumerate(
            [item for item in comments if _marker(item, AUDIT_PREFIX)], 1
        ):
            record = _marker(comment, AUDIT_PREFIX)
            supplied = record.pop("event_hash", None)
            if record.get("previous_hash") != previous:
                raise ValueError(f"GitHub audit chain broken at event {line_number}")
            expected = hashlib.sha256(_canonical(record).encode("utf-8")).hexdigest()
            if supplied != expected:
                raise ValueError(f"GitHub audit event tampered at event {line_number}")
            previous = supplied
        record = {
            "event_id": str(uuid.uuid4()), "occurred_at": datetime.now(UTC).isoformat(),
            "event": event, "actor": actor, "workflow_id": workflow_id,
            "details": details, "previous_hash": previous,
        }
        record["event_hash"] = hashlib.sha256(_canonical(record).encode("utf-8")).hexdigest()
        self.queue.add_comment(issue_number, f"{AUDIT_PREFIX}{_canonical(record)} -->")
        return record

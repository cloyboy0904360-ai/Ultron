"""Fail-closed business authority policy and audit primitives."""
from __future__ import annotations

import hashlib
import json
import os
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any


class WorkflowState(StrEnum):
    DRAFT = "DRAFT"
    READY = "READY"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    APPROVED = "APPROVED"
    EXECUTING = "EXECUTING"
    VERIFIED = "VERIFIED"
    BLOCKED = "BLOCKED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"


class Decision(StrEnum):
    ALLOW = "ALLOW"
    REQUIRE_OWNER_APPROVAL = "REQUIRE_OWNER_APPROVAL"
    DENY = "DENY"


AUTONOMOUS_ACTIONS = frozenset({
    "prospect.research", "prospect.qualify", "message.draft",
    "message.send_routine", "proposal.prepare", "contract.draft",
    "contract.onboard", "contract.deliver", "contract.status_update",
    "invoice.prepare", "payment.follow_up", "records.update",
    "delivery.schedule", "quality.check",
})
OWNER_APPROVAL_ACTIONS = frozenset({
    "contract.accept", "contract.sign", "contract.vary", "contract.terminate",
    "legal.attest", "legal.advice_or_opinion", "financial.commit",
    "payment.execute", "refund.issue", "credit.extend", "subscription.create",
    "spend.commit", "settlement.accept", "guarantee.give",
})
DENIED_ACTIONS = frozenset({
    "credential.reveal", "identity.impersonate", "security.control.disable",
    "audit.delete", "audit.rewrite",
})


@dataclass(frozen=True)
class Approval:
    approval_id: str
    action: str
    payload_sha256: str
    approved_by: str
    approved_at: str
    expires_at: str


@dataclass(frozen=True)
class Authorization:
    decision: Decision
    reason: str
    approval_id: str | None = None


def canonical_payload_hash(payload: dict[str, Any]) -> str:
    if not isinstance(payload, dict):
        raise TypeError("action payload must be a JSON object")
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def issue_owner_approval(*, action: str, payload: dict[str, Any], approved_by: str,
                         expires_at: str, owner_identity: str) -> Approval:
    """Issue an exact-scope approval after authentication by a trusted owner UI."""
    if action not in OWNER_APPROVAL_ACTIONS:
        raise ValueError("approval may only be issued for a restricted action")
    if not approved_by or approved_by != owner_identity:
        raise PermissionError("only the configured business owner may approve")
    expiry = datetime.fromisoformat(expires_at)
    if expiry.tzinfo is None or expiry <= datetime.now(UTC):
        raise ValueError("approval expiry must be a future timezone-aware timestamp")
    return Approval(str(uuid.uuid4()), action, canonical_payload_hash(payload), approved_by,
                    datetime.now(UTC).isoformat(), expiry.astimezone(UTC).isoformat())


def authorize_action(*, action: str, payload: dict[str, Any],
                     approval: Approval | None = None,
                     contract_payload: dict[str, Any] | None = None,
                     contract_approval: Approval | None = None,
                     now: datetime | None = None) -> Authorization:
    """Authorize one action only; unknown actions fail closed."""
    if action in DENIED_ACTIONS:
        return Authorization(Decision.DENY, "action is prohibited by policy")
    if action in AUTONOMOUS_ACTIONS:
        if action == "contract.deliver":
            if contract_payload is None or contract_approval is None:
                return Authorization(Decision.REQUIRE_OWNER_APPROVAL,
                                     "delivery requires the exact owner-approved contract")
            accepted = authorize_action(
                action="contract.accept", payload=contract_payload,
                approval=contract_approval, now=now,
            )
            if accepted.decision is Decision.REQUIRE_OWNER_APPROVAL:
                return Authorization(
                    Decision.REQUIRE_OWNER_APPROVAL,
                    "the exact contract acceptance requires owner approval",
                )
            if accepted.decision is not Decision.ALLOW:
                return Authorization(Decision.DENY, "contract approval is invalid or expired")
            return Authorization(
                Decision.ALLOW, "delivery is within the exact owner-approved contract",
                accepted.approval_id,
            )

        return Authorization(Decision.ALLOW, "within delegated operational authority")
    if action not in OWNER_APPROVAL_ACTIONS:
        return Authorization(Decision.DENY, "unknown action; default deny")
    if approval is None:
        return Authorization(Decision.REQUIRE_OWNER_APPROVAL, "owner approval is required")
    if approval.action != action:
        return Authorization(Decision.DENY, "approval action does not match")
    if approval.payload_sha256 != canonical_payload_hash(payload):
        return Authorization(Decision.DENY, "approved terms or amount have changed")
    if not approval.approved_by.strip():
        return Authorization(Decision.DENY, "approval has no identified approver")
    current = now or datetime.now(UTC)
    expiry = datetime.fromisoformat(approval.expires_at)
    if expiry.tzinfo is None or current.tzinfo is None or current >= expiry:
        return Authorization(Decision.DENY, "approval is expired or has invalid time data")
    return Authorization(Decision.ALLOW, "exact action and payload approved by owner",
                         approval.approval_id)


_TRANSITIONS = {
    WorkflowState.DRAFT: {WorkflowState.READY, WorkflowState.BLOCKED, WorkflowState.CANCELLED},
    WorkflowState.READY: {WorkflowState.AWAITING_APPROVAL, WorkflowState.EXECUTING,
                          WorkflowState.BLOCKED, WorkflowState.CANCELLED},
    WorkflowState.AWAITING_APPROVAL: {WorkflowState.APPROVED, WorkflowState.BLOCKED,
                                      WorkflowState.CANCELLED, WorkflowState.EXPIRED},
    WorkflowState.APPROVED: {WorkflowState.EXECUTING, WorkflowState.BLOCKED,
                             WorkflowState.CANCELLED, WorkflowState.EXPIRED},
    WorkflowState.EXECUTING: {WorkflowState.VERIFIED, WorkflowState.BLOCKED,
                              WorkflowState.FAILED},
    WorkflowState.BLOCKED: {WorkflowState.READY, WorkflowState.AWAITING_APPROVAL,
                            WorkflowState.CANCELLED},
    WorkflowState.FAILED: {WorkflowState.READY, WorkflowState.CANCELLED},
    WorkflowState.EXPIRED: {WorkflowState.AWAITING_APPROVAL, WorkflowState.CANCELLED},
    WorkflowState.VERIFIED: set(),
    WorkflowState.CANCELLED: set(),
}


def transition_workflow(current: WorkflowState, target: WorkflowState, *,
                        authorization: Authorization | None = None,
                        evidence_reference: str | None = None) -> WorkflowState:
    if target not in _TRANSITIONS[current]:
        raise ValueError(f"invalid workflow transition: {current.value} -> {target.value}")
    if target in {WorkflowState.APPROVED, WorkflowState.EXECUTING}:
        if authorization is None or authorization.decision is not Decision.ALLOW:
            raise PermissionError("a successful action authorization is required")
        if target is WorkflowState.APPROVED and not authorization.approval_id:
            raise PermissionError("owner approval evidence is required for APPROVED state")
    if target is WorkflowState.VERIFIED and not (evidence_reference and evidence_reference.strip()):
        raise PermissionError("VERIFIED requires an evidence reference")
    return target


class AuditLog:
    """Append-only JSONL audit with a verifiable SHA-256 hash chain."""
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def append(self, *, event: str, actor: str, workflow_id: str,
               details: dict[str, Any], occurred_at: str | None = None) -> dict[str, Any]:
        if not event.strip() or not actor.strip() or not workflow_id.strip():
            raise ValueError("event, actor and workflow_id are required")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        existing = self.read_verified()
        previous = existing[-1]["event_hash"] if existing else "0" * 64
        record = {
            "event_id": str(uuid.uuid4()),
            "occurred_at": occurred_at or datetime.now(UTC).isoformat(),
            "event": event, "actor": actor, "workflow_id": workflow_id,
            "details": details, "previous_hash": previous,
        }
        canonical = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        record["event_hash"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        return record

    def read_verified(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        records = []
        previous = "0" * 64
        for number, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
            record = json.loads(line)
            supplied = record.pop("event_hash", None)
            if record.get("previous_hash") != previous:
                raise ValueError(f"audit chain broken at line {number}")
            canonical = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            expected = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            if supplied != expected:
                raise ValueError(f"audit record tampered at line {number}")
            record["event_hash"] = supplied
            records.append(record)
            previous = supplied
        return records

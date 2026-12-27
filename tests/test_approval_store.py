from datetime import UTC, datetime, timedelta

import pytest

from ultron.approval_store import (
    AUDIT_PREFIX,
    GRANT_PREFIX,
    REQUEST_PREFIX,
    GitHubApprovalStore,
)
from ultron.authority import canonical_payload_hash


class FakeQueue:
    def __init__(self):
        self.items = []

    def comments(self, issue_number):
        return list(self.items)

    def add_comment(self, issue_number, body):
        self.items.append({
            "body": body, "created_at": datetime.now(UTC).isoformat(),
            "user": {"login": "ultron-bot"}, "author_association": "BOT",
        })


OWNER = "cloyboy0904360-ai"
PAYLOAD = {"contract_id": "C-1", "price_pence": 12500, "currency": "GBP"}


def grant(queue, approval_id, login=OWNER):
    queue.items.append({
        "body": f'{GRANT_PREFIX}{{"approval_id":"{approval_id}"}} -->',
        "created_at": datetime.now(UTC).isoformat(),
        "user": {"login": login}, "author_association": "OWNER",
    })


def test_request_persists_exact_action_hash_and_expiry():
    queue = FakeQueue()
    store = GitHubApprovalStore(queue, OWNER)
    request = store.request_approval(42, action="contract.sign", payload=PAYLOAD,
                                     requested_by="REVENUE")
    comment = next(x for x in queue.items if REQUEST_PREFIX in x["body"])
    assert request["payload_sha256"] == canonical_payload_hash(PAYLOAD)
    assert request["action"] == "contract.sign"
    assert request["approval_id"] in comment["body"]
    assert "price_pence" not in comment["body"]
    assert datetime.fromisoformat(request["expires_at"]) > datetime.now(UTC)


def test_duplicate_request_reuses_same_unexpired_request():
    queue = FakeQueue()
    store = GitHubApprovalStore(queue, OWNER)
    first = store.request_approval(42, action="payment.execute", payload=PAYLOAD,
                                   requested_by="FINANCE_CONTROL")
    second = store.request_approval(42, action="payment.execute", payload=PAYLOAD,
                                    requested_by="FINANCE_CONTROL")
    assert first["approval_id"] == second["approval_id"]
    assert sum(REQUEST_PREFIX in x["body"] for x in queue.items) == 1


def test_only_configured_owner_comment_grants_approval():
    queue = FakeQueue()
    store = GitHubApprovalStore(queue, OWNER)
    request = store.request_approval(42, action="contract.sign", payload=PAYLOAD,
                                     requested_by="REVENUE")
    grant(queue, request["approval_id"], login="someone-else")
    assert store.resolve_approval(42, action="contract.sign", payload=PAYLOAD) is None
    grant(queue, request["approval_id"])
    approval = store.resolve_approval(42, action="contract.sign", payload=PAYLOAD)
    assert approval is not None
    assert approval.approved_by == OWNER


def test_approval_is_bound_to_exact_action_and_payload():
    queue = FakeQueue()
    store = GitHubApprovalStore(queue, OWNER)
    request = store.request_approval(42, action="payment.execute", payload=PAYLOAD,
                                     requested_by="FINANCE_CONTROL")
    grant(queue, request["approval_id"])
    assert store.resolve_approval(42, action="refund.issue", payload=PAYLOAD) is None
    changed = {**PAYLOAD, "price_pence": 12501}
    assert store.resolve_approval(42, action="payment.execute", payload=changed) is None


def test_expired_approval_is_not_resolved():
    queue = FakeQueue()
    store = GitHubApprovalStore(queue, OWNER)
    request = store.request_approval(42, action="contract.sign", payload=PAYLOAD,
                                     requested_by="REVENUE")
    request["expires_at"] = (datetime.now(UTC) - timedelta(seconds=1)).isoformat()
    queue.items[0]["body"] = f"{REQUEST_PREFIX}{__import__('json').dumps(request)} -->"
    grant(queue, request["approval_id"])
    assert store.resolve_approval(42, action="contract.sign", payload=PAYLOAD) is None


def test_audit_events_are_hash_chained_and_verified():
    queue = FakeQueue()
    store = GitHubApprovalStore(queue, OWNER)
    first = store.append_audit(42, event="workflow.created", actor="ULTRON",
                               workflow_id="42", details={"state": "DRAFT"})
    second = store.append_audit(42, event="approval.requested", actor="SALES",
                                workflow_id="42", details={"action": "contract.sign"})
    assert second["previous_hash"] == first["event_hash"]
    assert sum(AUDIT_PREFIX in x["body"] for x in queue.items) == 2


def test_audit_tampering_fails_closed():
    queue = FakeQueue()
    store = GitHubApprovalStore(queue, OWNER)
    store.append_audit(42, event="workflow.created", actor="ULTRON",
                       workflow_id="42", details={"state": "DRAFT"})
    queue.items[0]["body"] = queue.items[0]["body"].replace("DRAFT", "APPROVED")
    with pytest.raises(ValueError, match="audit event tampered"):
        store.append_audit(42, event="approval.requested", actor="SALES",
                           workflow_id="42", details={})


def test_agents_cannot_request_approval_for_autonomous_or_unknown_action():
    queue = FakeQueue()
    store = GitHubApprovalStore(queue, OWNER)
    with pytest.raises(ValueError, match="owner-restricted"):
        store.request_approval(42, action="message.send_routine", payload={},
                               requested_by="REVENUE")
    with pytest.raises(ValueError, match="owner-restricted"):
        store.request_approval(42, action="made.up", payload={}, requested_by="REVENUE")


def test_consumed_approval_cannot_be_resolved_or_replayed():
    queue = FakeQueue()
    store = GitHubApprovalStore(queue, OWNER)
    request = store.request_approval(42, action="payment.execute", payload=PAYLOAD,
                                     requested_by="FINANCE_CONTROL")
    grant(queue, request["approval_id"])
    approval = store.resolve_approval(42, action="payment.execute", payload=PAYLOAD)
    assert approval is not None
    store.consume_approval(42, approval, actor="FINANCE_CONTROL", run_id="run-1")
    assert store.resolve_approval(42, action="payment.execute", payload=PAYLOAD) is None
    replacement = store.request_approval(
        42, action="payment.execute", payload=PAYLOAD, requested_by="FINANCE_CONTROL"
    )
    assert replacement["approval_id"] != request["approval_id"]


def test_audit_chain_detects_deleted_middle_event():
    queue = FakeQueue()
    store = GitHubApprovalStore(queue, OWNER)
    store.append_audit(42, event="one", actor="ULTRON", workflow_id="42", details={})
    store.append_audit(42, event="two", actor="ULTRON", workflow_id="42", details={})
    store.append_audit(42, event="three", actor="ULTRON", workflow_id="42", details={})
    audit_indexes = [i for i, item in enumerate(queue.items) if AUDIT_PREFIX in item["body"]]
    del queue.items[audit_indexes[1]]
    with pytest.raises(ValueError, match="audit chain broken"):
        store.append_audit(42, event="four", actor="ULTRON", workflow_id="42", details={})


def test_workflow_state_is_derived_from_verified_audit_chain():
    queue = FakeQueue()
    store = GitHubApprovalStore(queue, OWNER)
    store.set_state(42, "AWAITING_APPROVAL", actor="REVENUE",
                    details={"approval_id": "test-approval"})
    assert store.workflow_state(42) == "AWAITING_APPROVAL"
    audit_comment = next(item for item in queue.items if AUDIT_PREFIX in item["body"])
    audit_comment["body"] = audit_comment["body"].replace(
        "AWAITING_APPROVAL", "APPROVED"
    )
    with pytest.raises(ValueError, match="audit event tampered"):
        store.workflow_state(42)

from datetime import UTC, datetime, timedelta

import pytest

from ultron.authority import (
    Approval,
    AuditLog,
    Decision,
    WorkflowState,
    authorize_action,
    canonical_payload_hash,
    issue_owner_approval,
    transition_workflow,
)

OWNER = "business-owner"
PAYLOAD = {"contract_id": "C-001", "amount_pence": 12500, "currency": "GBP"}


def approval_for(action="payment.execute", payload=None):
    return issue_owner_approval(
        action=action, payload=payload or PAYLOAD, approved_by=OWNER, owner_identity=OWNER,
        expires_at=(datetime.now(UTC) + timedelta(hours=1)).isoformat(),
    )


def test_routine_business_operations_are_autonomous():
    for action in ("prospect.research", "message.send_routine", "contract.draft",
                   "contract.onboard", "invoice.prepare", "payment.follow_up"):
        assert authorize_action(action=action, payload={}).decision is Decision.ALLOW


def test_contract_delivery_requires_approved_terms():
    contract_payload = {"contract_id": "C-001", "scope": "five-page audit", "price_pence": 12500}
    assert authorize_action(action="contract.deliver", payload={}).decision is Decision.REQUIRE_OWNER_APPROVAL
    assert authorize_action(action="contract.deliver", payload={},
                            contract_payload=contract_payload).decision is Decision.REQUIRE_OWNER_APPROVAL
    contract_approval = approval_for("contract.accept", contract_payload)
    delivery = authorize_action(action="contract.deliver", payload={},
                                 contract_payload=contract_payload,
                                 contract_approval=contract_approval)
    assert delivery.decision is Decision.ALLOW
    assert delivery.approval_id == contract_approval.approval_id


@pytest.mark.parametrize("action", [
    "contract.accept", "contract.sign", "contract.vary", "legal.attest",
    "financial.commit", "payment.execute", "refund.issue", "subscription.create",
])
def test_legal_and_financial_actions_require_owner_approval(action):
    assert authorize_action(action=action, payload=PAYLOAD).decision is Decision.REQUIRE_OWNER_APPROVAL


def test_exact_owner_approval_authorizes_matching_action_and_payload():
    approval = approval_for()
    result = authorize_action(action="payment.execute", payload=PAYLOAD, approval=approval)
    assert result.decision is Decision.ALLOW
    assert result.approval_id == approval.approval_id


def test_approval_cannot_be_reused_for_changed_amount_or_terms():
    approval = approval_for()
    changed = {**PAYLOAD, "amount_pence": 12501}
    assert authorize_action(action="payment.execute", payload=changed,
                            approval=approval).decision is Decision.DENY


def test_approval_cannot_be_reused_for_another_action():
    assert authorize_action(action="refund.issue", payload=PAYLOAD,
                            approval=approval_for()).decision is Decision.DENY


def test_agents_cannot_issue_owner_approval():
    with pytest.raises(PermissionError, match="only the configured business owner"):
        issue_owner_approval(action="payment.execute", payload=PAYLOAD, approved_by="REVENUE",
                             owner_identity=OWNER,
                             expires_at=(datetime.now(UTC) + timedelta(hours=1)).isoformat())


def test_expired_approval_is_denied():
    approval = Approval("approval-1", "payment.execute", canonical_payload_hash(PAYLOAD),
                        OWNER, datetime.now(UTC).isoformat(),
                        (datetime.now(UTC) - timedelta(seconds=1)).isoformat())
    assert authorize_action(action="payment.execute", payload=PAYLOAD,
                            approval=approval).decision is Decision.DENY


def test_unknown_and_prohibited_actions_fail_closed():
    assert authorize_action(action="unknown.action", payload={}).decision is Decision.DENY
    assert authorize_action(action="audit.delete", payload={}).decision is Decision.DENY


def test_workflow_transitions_enforce_approval_checkpoint():
    assert transition_workflow(WorkflowState.READY, WorkflowState.AWAITING_APPROVAL) is WorkflowState.AWAITING_APPROVAL
    with pytest.raises(PermissionError, match="successful action authorization"):
        transition_workflow(WorkflowState.AWAITING_APPROVAL, WorkflowState.APPROVED)
    contract_approval = approval_for("contract.accept")
    auth = authorize_action(action="contract.accept", payload=PAYLOAD, approval=contract_approval)
    assert transition_workflow(WorkflowState.AWAITING_APPROVAL, WorkflowState.APPROVED,
                               authorization=auth) is WorkflowState.APPROVED
    with pytest.raises(ValueError, match="invalid workflow transition"):
        transition_workflow(WorkflowState.DRAFT, WorkflowState.EXECUTING)


def test_verified_workflow_is_terminal():
    with pytest.raises(ValueError, match="invalid workflow transition"):
        transition_workflow(WorkflowState.VERIFIED, WorkflowState.READY)
    auth = authorize_action(action="prospect.qualify", payload={})
    with pytest.raises(PermissionError, match="evidence reference"):
        transition_workflow(WorkflowState.EXECUTING, WorkflowState.VERIFIED,
                            authorization=auth)
    assert transition_workflow(WorkflowState.EXECUTING, WorkflowState.VERIFIED,
                               evidence_reference="report://verified/123") is WorkflowState.VERIFIED


def test_audit_log_appends_and_verifies_hash_chain(tmp_path):
    log = AuditLog(tmp_path / "audit.jsonl")
    first = log.append(event="workflow.created", actor="ULTRON", workflow_id="WF-1",
                       details={"state": "DRAFT"})
    second = log.append(event="approval.requested", actor="REVENUE", workflow_id="WF-1",
                        details={"action": "contract.sign"})
    records = log.read_verified()
    assert len(records) == 2
    assert second["previous_hash"] == first["event_hash"]


def test_audit_log_detects_tampering(tmp_path):
    path = tmp_path / "audit.jsonl"
    AuditLog(path).append(event="workflow.created", actor="ULTRON", workflow_id="WF-1",
                          details={"state": "DRAFT"})
    path.write_text(path.read_text().replace("DRAFT", "APPROVED"), encoding="utf-8")
    with pytest.raises(ValueError, match="audit record tampered"):
        AuditLog(path).read_verified()

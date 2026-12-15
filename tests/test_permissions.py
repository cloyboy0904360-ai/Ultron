import pytest

from ultron.permissions import PermissionStatus, decide_tool_permission


@pytest.mark.parametrize("agent", ["REVENUE", "COMMERCE", "OPERATIONS", "FINANCE_CONTROL"])
@pytest.mark.parametrize("action", ["research", "read", "draft", "calculate", "queue_task"])
def test_core_agents_can_run_safe_reversible_tools(agent, action):
    decision = decide_tool_permission(agent, action)
    assert decision.status is PermissionStatus.ALLOWED
    assert decision.allowed is True


@pytest.mark.parametrize(
    "action",
    [
        "send_message", "publish_listing", "purchase", "spend", "refund",
        "transfer", "account_change", "register", "accept_terms",
        "production_deploy", "delete",
    ],
)
def test_high_impact_tools_require_explicit_approval(action):
    decision = decide_tool_permission("REVENUE", action)
    assert decision.status is PermissionStatus.AWAITING_APPROVAL
    assert decision.allowed is False
    assert decision.approval_required is True


def test_explicit_approval_is_scoped_to_exact_action():
    decision = decide_tool_permission("COMMERCE", "publish_listing", approved_action="publish_listing")
    assert decision.status is PermissionStatus.ALLOWED
    assert decision.allowed is True


def test_approval_for_different_action_does_not_grant_permission():
    decision = decide_tool_permission("COMMERCE", "publish_listing", approved_action="send_message")
    assert decision.status is PermissionStatus.AWAITING_APPROVAL
    assert decision.allowed is False


@pytest.mark.parametrize("action", ["read_secret", "export_credentials", "impersonate", "bypass_controls"])
def test_prohibited_actions_are_denied_even_with_matching_approval(action):
    decision = decide_tool_permission("OPERATIONS", action, approved_action=action)
    assert decision.status is PermissionStatus.DENIED
    assert decision.allowed is False


def test_unknown_agent_and_unknown_tool_fail_closed():
    assert decide_tool_permission("UNKNOWN", "research").status is PermissionStatus.DENIED
    assert decide_tool_permission("REVENUE", "unregistered_tool").status is PermissionStatus.DENIED

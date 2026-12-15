"""Fail-closed permission policy for autonomous ULTRON tool calls."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class PermissionStatus(str, Enum):
    ALLOWED = "ALLOWED"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    DENIED = "DENIED"


@dataclass(frozen=True)
class ToolPermission:
    agent: str
    action: str
    status: PermissionStatus
    allowed: bool
    approval_required: bool
    reason: str


_COMMON_SAFE = frozenset({
    "research", "read", "draft", "calculate", "queue_task", "delegate_task",
    "evidence_write",
})
_AGENT_SAFE = {
    "REVENUE": _COMMON_SAFE,
    "COMMERCE": _COMMON_SAFE | {"supplier_check", "product_check"},
    "OPERATIONS": _COMMON_SAFE | {"code", "test", "workflow_check"},
    "FINANCE_CONTROL": _COMMON_SAFE | {"reconcile", "security_check"},
}
_APPROVAL_REQUIRED = frozenset({
    "send_message", "publish_listing", "purchase", "spend", "refund",
    "transfer", "account_change", "register", "accept_terms",
    "production_deploy", "merge", "external_commitment",
})
_ALWAYS_DENIED = frozenset({
    "read_secret", "export_credentials", "impersonate", "bypass_controls", "delete",
})


def _normalise(value: str) -> str:
    return value.strip().lower().replace("-", "_").replace(" ", "_")


def decide_tool_permission(
    agent: str,
    action: str,
    *,
    approved_action: str | None = None,
) -> ToolPermission:
    """Decide whether a named tool action is permitted; never executes the action.

    Approval is deliberately scoped to one exact action name. A general approval
    cannot be reused for another action, and prohibited actions remain denied.
    """
    core_agent = agent.strip().upper() if isinstance(agent, str) else ""
    tool_action = _normalise(action) if isinstance(action, str) else ""
    approved = _normalise(approved_action) if isinstance(approved_action, str) else ""

    if core_agent not in _AGENT_SAFE or not tool_action:
        return ToolPermission(core_agent, tool_action, PermissionStatus.DENIED, False, False,
                              "unknown agent or invalid action")
    if tool_action in _ALWAYS_DENIED:
        return ToolPermission(core_agent, tool_action, PermissionStatus.DENIED, False, False,
                              "prohibited action cannot be approved")
    if tool_action in _APPROVAL_REQUIRED:
        if approved == tool_action:
            return ToolPermission(core_agent, tool_action, PermissionStatus.ALLOWED, True, False,
                                  "exact action approval supplied")
        return ToolPermission(core_agent, tool_action, PermissionStatus.AWAITING_APPROVAL,
                              False, True, "explicit approval for this exact action is required")
    if tool_action in _AGENT_SAFE[core_agent]:
        return ToolPermission(core_agent, tool_action, PermissionStatus.ALLOWED, True, False,
                              "action is within the agent's reversible tool scope")
    return ToolPermission(core_agent, tool_action, PermissionStatus.DENIED, False, False,
                          "action is not registered for this agent")

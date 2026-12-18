"""Permission-enforced executor for registered deterministic ULTRON operations."""
from __future__ import annotations

from typing import Any

from ultron.agents import AGENT_OPERATIONS, TaskResult, execute_task
from ultron.permissions import decide_tool_permission

OPERATION_PERMISSION = {
    "break_down_objective": "draft",
    "draft_reply": "draft",
    "keyword_brief": "research",
    "draft_growth_experiment": "draft",
    "draft_customer_response": "draft",
    "draft_product_listing": "draft",
    "product_quality_check": "product_check",
    "supplier_evidence_check": "supplier_check",
    "calculate_unit_economics": "calculate",
    "fulfilment_readiness": "product_check",
    "code_review_checklist": "code",
    "prioritise_tasks": "draft",
    "workflow_readiness_check": "workflow_check",
    "diagnose_failure": "code",
    "calculate_margin": "calculate",
    "security_gate": "security_check",
    "summarise_kpis": "reconcile",
}


class ToolExecutor:
    """Run one registered operation only after role and permission checks pass."""

    def execute(self, agent: str, operation: str, payload: dict[str, Any]) -> TaskResult:
        core_agent = agent.upper() if isinstance(agent, str) else ""
        if core_agent not in AGENT_OPERATIONS:
            raise PermissionError("unknown ULTRON core agent")
        permission_action = OPERATION_PERMISSION.get(operation)
        if permission_action is None:
            raise PermissionError("no permission mapping for registered operation")
        if operation not in AGENT_OPERATIONS[core_agent]:
            raise PermissionError("operation not permitted for selected agent")
        decision = decide_tool_permission(core_agent, permission_action)
        if not decision.allowed:
            raise PermissionError(f"tool operation not permitted: {decision.reason}")
        return execute_task(core_agent, operation, payload)

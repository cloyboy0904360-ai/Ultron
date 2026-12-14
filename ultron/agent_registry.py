"""First-class registry for the sixteen ULTRON worker identities.

The four legacy groups remain policy domains. They are not schedulable worker
identities and do not confer group-wide permissions on individual agents.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AgentDefinition:
    agent_id: str
    group: str
    capabilities: frozenset[str]
    skills: tuple[str, ...] = ()
    allowed_tools: tuple[str, ...] = ()


_AGENT_ROWS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("nova", "REVENUE", ("break_down_objective",)),
    ("sales", "REVENUE", ("draft_reply",)),
    ("seo", "REVENUE", ("keyword_brief",)),
    ("growth", "REVENUE", ("draft_growth_experiment",)),
    ("customer", "REVENUE", ("draft_customer_response",)),
    ("product", "COMMERCE", ("draft_product_listing", "product_quality_check")),
    ("sourcing", "COMMERCE", ("supplier_evidence_check",)),
    ("pricing", "COMMERCE", ("calculate_unit_economics",)),
    ("pixel", "COMMERCE", ("product_quality_check",)),
    ("ops", "COMMERCE", ("fulfilment_readiness",)),
    ("forge", "OPERATIONS", ("code_review_checklist",)),
    ("pm", "OPERATIONS", ("prioritise_tasks",)),
    ("automation", "OPERATIONS", ("workflow_readiness_check",)),
    ("finance", "FINANCE_CONTROL", ("calculate_margin",)),
    ("guardian", "FINANCE_CONTROL", ("security_gate",)),
    ("analytics", "FINANCE_CONTROL", ("summarise_kpis",)),
)

AGENTS: dict[str, AgentDefinition] = {
    agent_id: AgentDefinition(
        agent_id=agent_id,
        group=group,
        capabilities=frozenset(capabilities),
        skills=(f"ultron-{agent_id}", "create-plan") if agent_id in {"nova", "pm", "forge", "automation"} else (f"ultron-{agent_id}",),
        allowed_tools=("Read", "Grep", "Glob"),
    )
    for agent_id, group, capabilities in _AGENT_ROWS
}


def get_agent(agent_id: str) -> AgentDefinition:
    """Return one registered agent by case-insensitive ID."""
    if not isinstance(agent_id, str):
        raise KeyError("unknown agent")
    normalized = agent_id.strip().lower()
    try:
        return AGENTS[normalized]
    except KeyError as exc:
        raise KeyError(f"unknown agent: {normalized}") from exc


def resolve_operation(agent_id: str, operation: str) -> str:
    """Return the policy group only when this exact agent owns the operation."""
    agent = get_agent(agent_id)
    if operation not in agent.capabilities:
        raise PermissionError(
            f"agent {agent.agent_id} is not permitted to execute {operation}"
        )
    return agent.group

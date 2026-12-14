import pytest

from ultron.agent_registry import AGENTS, get_agent, resolve_operation

EXPECTED = {
    "nova": ("REVENUE", {"break_down_objective"}),
    "sales": ("REVENUE", {"draft_reply"}),
    "seo": ("REVENUE", {"keyword_brief"}),
    "growth": ("REVENUE", {"draft_growth_experiment"}),
    "customer": ("REVENUE", {"draft_customer_response"}),
    "product": ("COMMERCE", {"draft_product_listing", "product_quality_check"}),
    "sourcing": ("COMMERCE", {"supplier_evidence_check"}),
    "pricing": ("COMMERCE", {"calculate_unit_economics"}),
    "pixel": ("COMMERCE", {"product_quality_check"}),
    "ops": ("COMMERCE", {"fulfilment_readiness"}),
    "forge": ("OPERATIONS", {"code_review_checklist"}),
    "pm": ("OPERATIONS", {"prioritise_tasks"}),
    "automation": ("OPERATIONS", {"workflow_readiness_check"}),
    "finance": ("FINANCE_CONTROL", {"calculate_margin"}),
    "guardian": ("FINANCE_CONTROL", {"security_gate"}),
    "analytics": ("FINANCE_CONTROL", {"summarise_kpis"}),
}


def test_registry_exposes_sixteen_independent_agents():
    assert set(AGENTS) == set(EXPECTED)


@pytest.mark.parametrize("agent_id,expected", EXPECTED.items())
def test_each_agent_has_its_own_group_and_capability_allowlist(agent_id, expected):
    group, capabilities = expected
    agent = get_agent(agent_id)
    assert agent.agent_id == agent_id
    assert agent.group == group
    assert set(agent.capabilities) == capabilities
    expected_skills = (f"ultron-{agent_id}", "create-plan") if agent_id in {"nova", "pm", "forge", "automation"} else (f"ultron-{agent_id}",)
    assert agent.skills == expected_skills
    assert agent.allowed_tools == ("Read", "Grep", "Glob")


def test_agent_operation_resolution_is_individual_not_group_wide():
    assert resolve_operation("seo", "keyword_brief") == "REVENUE"
    with pytest.raises(PermissionError):
        resolve_operation("seo", "draft_reply")


def test_unknown_agent_is_rejected():
    with pytest.raises(KeyError, match="unknown agent"):
        get_agent("unknown")


def test_agent_ids_are_case_insensitive():
    assert get_agent("NOVA") == get_agent("nova")

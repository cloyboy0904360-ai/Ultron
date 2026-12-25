from pathlib import Path

from ultron.agents import AGENT_LABELS
from ultron.ai_adapter import ALLOWED_PROFILES_BY_AGENT

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "agent-runtime.yml"


def test_ops_role_is_routed_to_the_operations_worker() -> None:
    assert "agent:ops" in AGENT_LABELS["OPERATIONS"]
    assert "agent:ops" not in AGENT_LABELS["COMMERCE"]


def test_runtime_executes_ready_tasks_without_enabling_external_providers() -> None:
    workflow = WORKFLOW.read_text(encoding="utf-8")

    assert workflow.count("--execute") == 2
    assert workflow.count("ULTRON_AI_ENABLED: 'false'") == 2
    assert workflow.count("ULTRON_HEARTBEAT_ENABLED: 'false'") == 2
    assert "secrets.OPENROUTER_API_KEY" not in workflow
    assert "secrets.ULTRON_HEARTBEAT_URL" not in workflow


def test_all_specialist_profiles_are_allowlisted_for_their_core_worker() -> None:
    assert {"nova", "sales", "seo"} <= ALLOWED_PROFILES_BY_AGENT["REVENUE"]
    assert {"pixel"} <= ALLOWED_PROFILES_BY_AGENT["COMMERCE"]
    assert {"forge", "ops", "pm"} <= ALLOWED_PROFILES_BY_AGENT["OPERATIONS"]
    assert {"finance", "guardian"} <= ALLOWED_PROFILES_BY_AGENT["FINANCE_CONTROL"]

from pathlib import Path

from ultron.agents import AGENT_LABELS
from ultron.ai_adapter import ALLOWED_PROFILES_BY_AGENT

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "agent-runtime.yml"


def test_ops_role_is_routed_to_the_operations_worker() -> None:
    assert "agent:ops" in AGENT_LABELS["OPERATIONS"]
    assert "agent:ops" not in AGENT_LABELS["COMMERCE"]


def test_runtime_keeps_ai_opt_in_and_scopes_provider_credentials() -> None:
    workflow = WORKFLOW.read_text(encoding="utf-8")

    assert workflow.count("--execute") == 3
    assert workflow.count("ULTRON_AI_ENABLED: ${{ vars.ULTRON_AI_ENABLED || 'false' }}") == 2
    assert workflow.count("ULTRON_LLM_PROVIDER: ${{ vars.ULTRON_LLM_PROVIDER || '' }}") == 2
    assert workflow.count("ULTRON_HEARTBEAT_ENABLED: 'false'") == 3
    for provider, secret in (
        ("groq", "GROQ_API_KEY"),
        ("nvidia_nim", "NVIDIA_API_KEY"),
        ("ovhcloud", "OVHCLOUD_AI_API_KEY"),
        ("chutes", "CHUTES_API_KEY"),
        ("llm7", "LLM7_API_KEY"),
    ):
        expression = f"${{{{ vars.ULTRON_LLM_PROVIDER == '{provider}' && secrets.{secret} || '' }}}}"
        assert workflow.count(f"{secret}: {expression}") == 2
    assert "secrets.ULTRON_HEARTBEAT_URL" not in workflow


def test_all_specialist_profiles_are_allowlisted_for_their_core_worker() -> None:
    assert {"nova", "sales", "seo"} <= ALLOWED_PROFILES_BY_AGENT["REVENUE"]
    assert {"pixel"} <= ALLOWED_PROFILES_BY_AGENT["COMMERCE"]
    assert {"forge", "ops", "pm"} <= ALLOWED_PROFILES_BY_AGENT["OPERATIONS"]
    assert {"finance", "guardian"} <= ALLOWED_PROFILES_BY_AGENT["FINANCE_CONTROL"]


def test_issue_and_scheduled_workers_share_the_same_core_agent_lock() -> None:
    workflow = WORKFLOW.read_text(encoding="utf-8")
    issue_worker = workflow.split("  issue_worker:", 1)[1].split(
        "  nova_public_discovery:", 1
    )[0]
    scheduled_workers = workflow.split("  scheduled_workers:", 1)[1]

    # Label-triggered and scheduled runs must contend on the same core-worker
    # lock; issue-number-only locking leaves a race between the two workflows.
    assert "group: >-" in issue_worker
    assert "ultron-agent-${{" in issue_worker
    assert "group: ultron-agent-${{ matrix.agent }}" in scheduled_workers

    for agent, labels in {
        "REVENUE": ["agent:nova", "agent:sales", "agent:seo", "agent:growth", "agent:customer"],
        "COMMERCE": ["agent:product", "agent:sourcing", "agent:pricing", "agent:pixel"],
        "OPERATIONS": ["agent:forge", "agent:pm", "agent:automation", "agent:ops"],
        "FINANCE_CONTROL": ["agent:finance", "agent:guardian", "agent:analytics"],
    }.items():
        assert f"&& '{agent}') ||" in issue_worker
        for label in labels:
            assert label in issue_worker

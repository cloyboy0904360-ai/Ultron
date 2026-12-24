from pathlib import Path

WORKFLOW = Path(__file__).parents[1] / ".github" / "workflows" / "agent-runtime.yml"


def test_runtime_workflow_explicitly_disables_external_providers():
    workflow = WORKFLOW.read_text(encoding="utf-8")

    assert workflow.count("ULTRON_HEARTBEAT_ENABLED: 'false'") == 2
    assert workflow.count("ULTRON_AI_ENABLED: 'false'") == 2
    assert "secrets.ULTRON_HEARTBEAT_URL" not in workflow
    assert "secrets.OPENROUTER_API_KEY" not in workflow
    assert "--execute" not in workflow

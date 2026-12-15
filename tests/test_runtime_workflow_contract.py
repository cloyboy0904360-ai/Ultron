from pathlib import Path


WORKFLOW = Path(".github/workflows/agent-runtime.yml").read_text(encoding="utf-8")


def test_issue_worker_waits_for_ready_label_and_reads_issue_capability_labels():
    assert "types: [opened, labeled]" in WORKFLOW
    assert "github.event.label.name == 'status:ready'" in WORKFLOW
    assert "contains(toJSON(github.event.issue.labels), 'status:ready')" in WORKFLOW
    assert "ULTRON_ISSUE_LABELS:" in WORKFLOW
    assert "ULTRON_AGENT_LABEL: ${{ github.event.label.name }}" not in WORKFLOW


def test_issue_and_scheduled_workers_share_core_agent_concurrency_groups():
    assert ") && 'REVENUE' || (" in WORKFLOW
    assert ") && 'COMMERCE' || (" in WORKFLOW
    assert ") && 'OPERATIONS' || 'FINANCE_CONTROL'" in WORKFLOW
    assert "group: ultron-agent-${{ matrix.agent }}" in WORKFLOW
    assert "group: ultron-agent-${{ github.event.label.name }}" not in WORKFLOW

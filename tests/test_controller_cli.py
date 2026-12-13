import json
import sys
from pathlib import Path

from ultron import controller as controller_module
from ultron import worker


def test_controller_cli_runs_one_bounded_cycle(monkeypatch, capsys):
    monkeypatch.setattr(
        controller_module.Controller,
        "run_cycle",
        lambda self: {"status": "COMPLETED", "cycle_id": "cycle-1"},
    )
    heartbeat_calls = []
    monkeypatch.setattr(worker, "send_heartbeat", lambda result, agent, queue: heartbeat_calls.append((result, agent)) or True, raising=False)
    monkeypatch.setattr(worker.GitHubQueue, "from_environment", lambda: object())
    monkeypatch.setattr(sys, "argv", ["ultron.worker", "--controller"])

    exit_code = worker.main()

    assert exit_code == 0
    result = json.loads(capsys.readouterr().out)
    assert result == {"status": "COMPLETED", "cycle_id": "cycle-1", "heartbeat_status": "SENT"}
    assert heartbeat_calls == [(result, "CONTROLLER")]


def test_legacy_single_agent_cli_remains_supported(monkeypatch, capsys):
    class FakeWorker:
        def __init__(self, agent, queue):
            self.agent = agent
            self.queue = queue

        def run_once(self):
            return {"agent": self.agent, "status": "COMPLETED"}

    heartbeat_calls = []
    monkeypatch.setattr(worker, "send_heartbeat", lambda result, agent, queue: heartbeat_calls.append((result, agent)) or True, raising=False)
    monkeypatch.setattr(worker, "AgentWorker", FakeWorker)
    monkeypatch.setattr(worker.GitHubQueue, "from_environment", lambda: object())
    monkeypatch.setattr(sys, "argv", ["ultron.worker", "--agent", "FINANCE"])

    exit_code = worker.main()

    assert exit_code == 0
    result = json.loads(capsys.readouterr().out)
    assert result == {"agent": "FINANCE", "status": "COMPLETED", "heartbeat_status": "SENT"}
    assert heartbeat_calls == [(result, "FINANCE")]


def test_recurring_workflow_uses_controller_and_public_ledger():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github/workflows/agent-runtime.yml").read_text(encoding="utf-8")

    assert 'cron: "*/5 * * * *"' in workflow
    assert "python -m ultron.worker --controller" in workflow
    assert 'ULTRON_KNOWLEDGE_ISSUE_NUMBER: "76"' in workflow
    assert "ULTRON_HEARTBEAT_URL: ${{ secrets.ULTRON_HEARTBEAT_URL }}" in workflow
    assert "contents: read" in workflow
    assert "issues: write" in workflow
    assert "author_association" in workflow
    assert "matrix:" not in workflow


def test_controller_cli_reports_startup_failure_without_agent_name(monkeypatch, capsys):
    def fail_to_connect():
        raise worker.GitHubAPIError("missing GitHub token")

    monkeypatch.setattr(worker.GitHubQueue, "from_environment", fail_to_connect)
    monkeypatch.setattr(worker, "send_heartbeat", lambda result, agent, queue: None, raising=False)
    monkeypatch.setattr(sys, "argv", ["ultron.worker", "--controller"])

    exit_code = worker.main()

    assert exit_code == 1
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "FAILED"
    assert result["agent"] == "CONTROLLER"
    assert result["heartbeat_status"] == "SKIPPED"


def test_controller_cli_returns_heartbeat_failure_code(monkeypatch, capsys):
    def fail_heartbeat(result, agent, queue):
        raise RuntimeError("heartbeat URL is not configured")

    monkeypatch.setattr(worker, "send_heartbeat", fail_heartbeat, raising=False)
    monkeypatch.setattr(worker.GitHubQueue, "from_environment", lambda: object())
    monkeypatch.setattr(
        controller_module.Controller,
        "run_cycle",
        lambda self: {"status": "COMPLETED", "cycle_id": "cycle-2"},
    )
    monkeypatch.setattr(sys, "argv", ["ultron.worker", "--controller"])

    exit_code = worker.main()

    assert exit_code == 2
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "HEARTBEAT_FAILED"

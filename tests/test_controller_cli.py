import json
import sys
from pathlib import Path

from ultron import worker


def test_controller_cli_runs_one_bounded_cycle(monkeypatch, capsys):
    class FakeController:
        def __init__(self, queue):
            self.queue = queue

        def run_cycle(self):
            return {"status": "COMPLETED", "cycle_id": "cycle-1"}

    monkeypatch.setattr(worker, "Controller", FakeController, raising=False)
    monkeypatch.setattr(worker.GitHubQueue, "from_environment", lambda: object())
    monkeypatch.setattr(sys, "argv", ["ultron.worker", "--controller"])

    exit_code = worker.main()

    assert exit_code == 0
    assert json.loads(capsys.readouterr().out) == {
        "status": "COMPLETED",
        "cycle_id": "cycle-1",
    }


def test_legacy_single_agent_cli_remains_supported(monkeypatch, capsys):
    class FakeWorker:
        def __init__(self, agent, queue):
            self.agent = agent
            self.queue = queue

        def run_once(self):
            return {"agent": self.agent, "status": "COMPLETED"}

    monkeypatch.setattr(worker, "AgentWorker", FakeWorker)
    monkeypatch.setattr(worker.GitHubQueue, "from_environment", lambda: object())
    monkeypatch.setattr(sys, "argv", ["ultron.worker", "--agent", "FINANCE"])

    exit_code = worker.main()

    assert exit_code == 0
    assert json.loads(capsys.readouterr().out) == {
        "agent": "FINANCE",
        "status": "COMPLETED",
    }


def test_recurring_workflow_uses_controller_and_public_ledger():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github/workflows/agent-runtime.yml").read_text(encoding="utf-8")

    assert 'cron: "*/5 * * * *"' in workflow
    assert "python -m ultron.worker --controller" in workflow
    assert 'ULTRON_KNOWLEDGE_ISSUE_NUMBER: "76"' in workflow
    assert "contents: read" in workflow
    assert "issues: write" in workflow
    assert "author_association" in workflow
    assert "matrix:" not in workflow

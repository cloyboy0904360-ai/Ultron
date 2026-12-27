import hashlib
import hmac
import importlib.util
import json
from pathlib import Path

import pytest

from ultron.execution import ExecutionLedger, SharedExecutionLayer


AUDITOR_SECRET = "test-only-auditor-signing-secret-32-bytes"


def auditor_signature(task_id, evidence, secret=AUDITOR_SECRET):
    canonical = json.dumps(evidence, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    message = f"{task_id}\\nauditor\\n{digest}".encode()
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()



def test_verified_stage_automatically_creates_next_stage_for_existing_worker(tmp_path, monkeypatch):
    ledger = ExecutionLedger(tmp_path / "rolling.sqlite3")
    pipeline = ledger.create_pipeline(
        "lead-generation",
        "Validate a UK lead-generation offer",
        [
            {
                "department_id": "nova",
                "objective": "Research the target market",
                "required_evidence": ["source_url"],
            },
            {
                "department_id": "sales",
                "objective": "Prepare a qualified customer shortlist",
                "required_evidence": ["qualification_method"],
            },
            {
                "department_id": "auditor",
                "objective": "Independently audit the validation pack",
                "required_evidence": ["audit_result"],
            },
        ],
    )

    first = ledger.get(pipeline["current_task_id"])
    assert first.department_id == "nova"
    assert first.runtime_owner == "REVENUE"

    layer = SharedExecutionLayer(ledger)
    layer.run_ai(
        first.task_id,
        provider=lambda worker, profile, prompt: {"summary": "Market reviewed"},
    )
    evidence = {"source_url": "https://example.org/market"}
    monkeypatch.setenv("ULTRON_AUDITOR_HMAC_SECRET", AUDITOR_SECRET)
    advanced = ledger.verify(
        first.task_id, "auditor", evidence,
        signature=auditor_signature(first.task_id, evidence),
    )

    assert advanced.status == "VERIFIED"
    snapshot = ledger.get_pipeline(pipeline["pipeline_id"])
    assert snapshot["status"] == "RUNNING"
    assert snapshot["current_stage_index"] == 1
    next_task = ledger.get(snapshot["current_task_id"])
    assert next_task.department_id == "sales"
    assert next_task.runtime_owner == "REVENUE"
    assert next_task.status == "READY"
    assert any(
        event["event"] == "pipeline.stage_triggered"
        for event in ledger.events(first.task_id)
    )


def test_three_pipelines_can_progress_independently(tmp_path):
    ledger = ExecutionLedger(tmp_path / "parallel.sqlite3")
    pipelines = [
        ledger.create_pipeline(
            name,
            f"Validate {name}",
            [
                {
                    "department_id": department,
                    "objective": f"Research {name}",
                    "required_evidence": ["source"],
                },
                {
                    "department_id": "sales",
                    "objective": f"Prepare {name} offer",
                    "required_evidence": ["offer"],
                },
            ],
        )
        for name, department in (
            ("lead-generation", "nova"),
            ("website-auditing", "nova"),
            ("tender-intelligence", "scout"),
        )
    ]

    assert len({item["pipeline_id"] for item in pipelines}) == 3
    assert {ledger.get(item["current_task_id"]).runtime_owner for item in pipelines} == {
        "REVENUE"
    }
    assert [ledger.get_pipeline(item["pipeline_id"])["status"] for item in pipelines] == [
        "RUNNING",
        "RUNNING",
        "RUNNING",
    ]


def test_pipeline_does_not_advance_without_independent_verification(tmp_path):
    ledger = ExecutionLedger(tmp_path / "gate.sqlite3")
    pipeline = ledger.create_pipeline(
        "guarded",
        "Test verification gate",
        [
            {
                "department_id": "nova",
                "objective": "Research",
                "required_evidence": ["source"],
            },
            {
                "department_id": "sales",
                "objective": "Prepare offer",
                "required_evidence": ["offer"],
            },
        ],
    )
    task = ledger.get(pipeline["current_task_id"])
    SharedExecutionLayer(ledger).run_ai(
        task.task_id, provider=lambda worker, profile, prompt: {"draft": "candidate"}
    )
    with pytest.raises(PermissionError, match="AUDITOR"):
        ledger.verify(task.task_id, "nova", {"source": "https://example.org"}, signature="0" * 64)
    snapshot = ledger.get_pipeline(pipeline["pipeline_id"])
    assert snapshot["current_stage_index"] == 0
    assert snapshot["current_task_id"] == task.task_id


def test_final_verified_stage_completes_only_its_own_pipeline(tmp_path, monkeypatch):
    ledger = ExecutionLedger(tmp_path / "complete.sqlite3")
    pipeline = ledger.create_pipeline(
        "single-stage",
        "Complete one stage",
        [
            {
                "department_id": "nova",
                "objective": "Research",
                "required_evidence": ["source"],
            }
        ],
    )
    task = ledger.get(pipeline["current_task_id"])
    SharedExecutionLayer(ledger).run_ai(
        task.task_id, provider=lambda worker, profile, prompt: {"summary": "done"}
    )
    evidence = {"source": "https://example.org"}
    import os
    os.environ["ULTRON_AUDITOR_HMAC_SECRET"] = AUDITOR_SECRET
    ledger.verify(task.task_id, "auditor", evidence, signature=auditor_signature(task.task_id, evidence))
    assert ledger.get_pipeline(pipeline["pipeline_id"])["status"] == "COMPLETED"


def test_pipeline_rejects_unknown_department_and_empty_stages(tmp_path):
    ledger = ExecutionLedger(tmp_path / "invalid.sqlite3")
    with pytest.raises(ValueError, match="at least one stage"):
        ledger.create_pipeline("empty", "No stages", [])
    with pytest.raises(ValueError, match="unknown ULTRON department"):
        ledger.create_pipeline(
            "bad", "Bad stage", [{"department_id": "not-a-department", "objective": "x"}]
        )


def test_existing_worker_can_poll_and_process_its_next_ledger_task(tmp_path):
    ledger = ExecutionLedger(tmp_path / "worker-poll.sqlite3")
    task = ledger.submit(
        "forge", "Check a safe implementation", required_evidence=["test_result"]
    )
    layer = SharedExecutionLayer(ledger)
    assert ledger.next_ready_task("OPERATIONS").task_id == task.task_id
    result = layer.run_next(
        "OPERATIONS",
        provider=lambda worker, profile, prompt: {"summary": "checked"},
    )
    assert result.status == "NOT_VERIFIED"
    assert result.runtime_owner == "OPERATIONS"
    assert ledger.next_ready_task("OPERATIONS") is None


def test_worker_poll_is_scoped_to_its_existing_assignment(tmp_path):
    ledger = ExecutionLedger(tmp_path / "worker-scope.sqlite3")
    ledger.submit("nova", "Revenue task")
    assert ledger.next_ready_task("COMMERCE") is None
    with pytest.raises(ValueError, match="unknown ULTRON execution worker"):
        ledger.next_ready_task("NEW_WORKER")


def test_continuous_worker_entrypoint_uses_existing_worker_and_ledger(tmp_path):
    from ultron.worker import run_ledger_once

    ledger = ExecutionLedger(tmp_path / "service.sqlite3")
    task = ledger.submit("scout", "Find one official tender source")
    result = run_ledger_once(
        "REVENUE", str(tmp_path / "service.sqlite3"), execute=True,
        provider=lambda worker, profile, prompt: {"source": "https://example.gov.uk"},
    )
    assert result["status"] == "NOT_VERIFIED"
    assert result["task_id"] == task.task_id
    assert result["agent"] == "REVENUE"



def test_ledger_worker_dry_run_does_not_claim_or_recover_tasks(tmp_path):
    from ultron.worker import run_ledger_once

    database = tmp_path / "dry-run.sqlite3"
    ledger = ExecutionLedger(database)
    task = ledger.submit("nova", "Preview a research task")

    result = run_ledger_once("REVENUE", str(database), execute=False)

    assert result == {
        "agent": "REVENUE",
        "status": "DRY_RUN",
        "task_id": task.task_id,
        "department_id": "nova",
        "processed": 0,
    }
    unchanged = ledger.get(task.task_id)
    assert unchanged.status == "READY"
    assert unchanged.attempts == 0
    assert unchanged.lease_token is None


def test_continuous_worker_entrypoint_reports_idle(tmp_path):
    from ultron.worker import run_ledger_once

    result = run_ledger_once("COMMERCE", str(tmp_path / "empty.sqlite3"))
    assert result == {"agent": "COMMERCE", "status": "IDLE", "processed": 0}


def test_revenue_pipeline_bootstrap_is_idempotent(tmp_path):\n    import importlib.util
    bootstrap_path = Path(__file__).resolve().parents[1] / "scripts" / "bootstrap_revenue_pipelines.py"
    spec = importlib.util.spec_from_file_location("bootstrap_revenue_pipelines", bootstrap_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    bootstrap = module.bootstrap

    database = tmp_path / "seeded.sqlite3"
    first = bootstrap(database)
    second = bootstrap(database)
    assert [item["status"] for item in first] == ["CREATED"] * 5
    assert [item["status"] for item in second] == ["EXISTS"] * 5
    ledger = ExecutionLedger(database)
    assert {item["name"] for item in ledger.list_pipelines()} == {
        "airwise-uk", "trucks-ai", "airwise-agency", "builderflow-ai", "remote-employment"
    }

from __future__ import annotations

import pytest

from ultron.execution import ExecutionLedger


APPROVAL_SECRET = "test-owner-approval-secret-with-32-bytes"
AUDITOR_SECRET = "test-independent-auditor-secret-with-32-bytes"


def configure_trusted_services(monkeypatch):
    monkeypatch.setenv("ULTRON_APPROVAL_HMAC_SECRET", APPROVAL_SECRET)
    monkeypatch.setenv("ULTRON_AUDITOR_HMAC_SECRET", AUDITOR_SECRET)


def test_empty_ledger_reports_healthy_only_when_trusted_services_are_configured(
    tmp_path, monkeypatch
):
    configure_trusted_services(monkeypatch)
    ledger = ExecutionLedger(tmp_path / "ledger.sqlite3")

    report = ledger.health_check()

    assert report["status"] == "HEALTHY"
    assert report["issues"] == []
    assert report["integrity_check"] == ["ok"]
    assert report["foreign_key_violations"] == 0
    assert report["task_counts"] == {}
    assert report["pipeline_counts"] == {}
    assert report["approval_service_configured"] is True
    assert report["auditor_service_configured"] is True


def test_health_report_does_not_expose_missing_or_configured_secrets(tmp_path, monkeypatch):
    monkeypatch.delenv("ULTRON_APPROVAL_HMAC_SECRET", raising=False)
    monkeypatch.delenv("ULTRON_AUDITOR_HMAC_SECRET", raising=False)
    ledger = ExecutionLedger(tmp_path / "ledger.sqlite3")

    report = ledger.health_check()

    assert report["status"] == "DEGRADED"
    assert "owner_approval_service_not_configured" in report["issues"]
    assert "auditor_service_not_configured" in report["issues"]
    assert APPROVAL_SECRET not in repr(report)
    assert AUDITOR_SECRET not in repr(report)


def test_health_check_reports_expired_lease_without_mutating_or_recovering_it(
    tmp_path, monkeypatch
):
    from ultron import execution

    configure_trusted_services(monkeypatch)
    clock = [4_000.0]
    monkeypatch.setattr(execution.time, "time", lambda: clock[0])
    ledger = ExecutionLedger(tmp_path / "ledger.sqlite3")
    task = ledger.submit("nova", "Research a bounded opportunity")
    claimed = ledger.claim(task.task_id, "REVENUE")
    clock[0] += 301

    report = ledger.health_check()

    assert report["status"] == "DEGRADED"
    assert report["expired_leases"] == 1
    assert "expired_leases_present" in report["issues"]
    unchanged = ledger.get(task.task_id)
    assert unchanged.status == "RUNNING"
    assert unchanged.lease_token == claimed.lease_token


def test_health_check_reports_tasks_that_exhausted_retry_budget(tmp_path, monkeypatch):
    configure_trusted_services(monkeypatch)
    ledger = ExecutionLedger(tmp_path / "ledger.sqlite3")
    task = ledger.submit(
        "nova", "Research a bounded opportunity", max_attempts=1
    )
    claimed = ledger.claim(task.task_id, "REVENUE")
    ledger.fail(
        task.task_id,
        "REVENUE",
        "synthetic failure",
        lease_token=claimed.lease_token,
    )

    report = ledger.health_check()

    assert report["status"] == "DEGRADED"
    assert report["exhausted_tasks"] == 1
    assert "retry_budget_exhausted" in report["issues"]

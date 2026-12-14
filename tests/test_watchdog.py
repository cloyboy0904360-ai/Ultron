from datetime import UTC, datetime, timedelta

from ultron.agent_registry import AGENTS
from ultron.watchdog import evaluate_agent_jobs


def test_watchdog_reports_recent_success_and_missing_agents():
    now = datetime(2026, 12, 14, tzinfo=UTC)
    jobs = [{
        "name": "nova agent",
        "status": "completed",
        "conclusion": "success",
        "started_at": (now - timedelta(minutes=2)).isoformat(),
        "completed_at": (now - timedelta(minutes=1)).isoformat(),
    }]
    report = evaluate_agent_jobs(jobs, now=now, stale_after_seconds=1800)
    assert report["nova"]["status"] == "ONLINE"
    assert report["sales"]["status"] == "UNKNOWN"
    assert set(report) == set(AGENTS)


def test_watchdog_marks_recent_failure_and_old_run_stale():
    now = datetime(2026, 12, 14, tzinfo=UTC)
    jobs = [
        {
            "name": "sales agent",
            "status": "completed",
            "conclusion": "failure",
            "started_at": (now - timedelta(minutes=3)).isoformat(),
            "completed_at": (now - timedelta(minutes=2)).isoformat(),
        },
        {
            "name": "seo agent",
            "status": "completed",
            "conclusion": "success",
            "started_at": (now - timedelta(hours=1)).isoformat(),
            "completed_at": (now - timedelta(minutes=59)).isoformat(),
        },
    ]
    report = evaluate_agent_jobs(jobs, now=now, stale_after_seconds=1800)
    assert report["sales"]["status"] == "FAILED"
    assert report["seo"]["status"] == "STALE"


def test_watchdog_marks_active_recent_job_running():
    now = datetime(2026, 12, 14, tzinfo=UTC)
    report = evaluate_agent_jobs([{
        "name": "guardian agent",
        "status": "in_progress",
        "conclusion": None,
        "started_at": (now - timedelta(minutes=1)).isoformat(),
        "completed_at": None,
    }], now=now, stale_after_seconds=1800)
    assert report["guardian"]["status"] == "RUNNING"

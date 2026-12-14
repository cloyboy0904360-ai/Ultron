from datetime import datetime, timedelta, timezone

from ultron.monitoring import get_health, record_heartbeat
from ultron.task_runtime import TaskStore


def test_fresh_heartbeat_is_online_for_that_agent_only(tmp_path):
    store = TaskStore(tmp_path / "monitor.sqlite")
    now = datetime(2026, 12, 14, tzinfo=timezone.utc)
    record_heartbeat(store, "nova", "run-1", "IDLE", now=now)
    assert get_health(store, "nova", now=now, stale_after_seconds=90) == "ONLINE"
    assert get_health(store, "sales", now=now, stale_after_seconds=90) == "UNKNOWN"


def test_stale_heartbeat_is_not_reported_online(tmp_path):
    store = TaskStore(tmp_path / "monitor.sqlite")
    now = datetime(2026, 12, 14, tzinfo=timezone.utc)
    record_heartbeat(store, "nova", "run-1", "IDLE", now=now - timedelta(seconds=91))
    assert get_health(store, "nova", now=now, stale_after_seconds=90) == "STALE"


def test_heartbeat_is_distinct_from_task_success(tmp_path):
    store = TaskStore(tmp_path / "monitor.sqlite")
    now = datetime(2026, 12, 14, tzinfo=timezone.utc)
    record_heartbeat(store, "seo", "run-2", "RUNNING", now=now)
    assert get_health(store, "seo", now=now, stale_after_seconds=90) == "ONLINE"

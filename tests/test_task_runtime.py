from datetime import datetime, timedelta, timezone

import pytest

from ultron.task_runtime import TaskStatus, TaskStore


def test_submit_persists_task_and_idempotency_key(tmp_path):
    store = TaskStore(tmp_path / "tasks.sqlite")
    first = store.submit("seo", "keyword_brief", {"seed_topic": "pet travel"}, "request-1")
    duplicate = store.submit("seo", "keyword_brief", {"seed_topic": "pet travel"}, "request-1")
    assert first.task_id == duplicate.task_id
    assert first.status is TaskStatus.READY
    assert store.get(first.task_id).input_data == {"seed_topic": "pet travel"}


def test_unknown_agent_and_disallowed_operation_are_rejected(tmp_path):
    store = TaskStore(tmp_path / "tasks.sqlite")
    with pytest.raises(KeyError, match="unknown agent"):
        store.submit("not-a-bot", "keyword_brief", {})
    with pytest.raises(PermissionError):
        store.submit("seo", "draft_reply", {})


def test_claim_is_agent_scoped_and_only_claimed_once(tmp_path):
    store = TaskStore(tmp_path / "tasks.sqlite")
    task = store.submit("seo", "keyword_brief", {"seed_topic": "x"}, "seo-1")
    assert store.claim("sales") is None
    claimed = store.claim("seo")
    assert claimed.task_id == task.task_id
    assert claimed.status is TaskStatus.CLAIMED
    assert store.claim("seo") is None


def test_expired_lease_is_reclaimed_and_attempt_increments(tmp_path):
    store = TaskStore(tmp_path / "tasks.sqlite")
    now = datetime(2026, 12, 14, tzinfo=timezone.utc)
    task = store.submit("seo", "keyword_brief", {"seed_topic": "x"}, "lease-1", now=now)
    first = store.claim("seo", lease_seconds=30, now=now)
    assert first.attempt == 1
    reclaimed = store.claim("seo", lease_seconds=30, now=now + timedelta(seconds=31))
    assert reclaimed.task_id == task.task_id
    assert reclaimed.attempt == 2


def test_retry_ceiling_moves_expired_task_to_failed(tmp_path):
    store = TaskStore(tmp_path / "tasks.sqlite", max_attempts=1)
    now = datetime(2026, 12, 14, tzinfo=timezone.utc)
    task = store.submit("seo", "keyword_brief", {"seed_topic": "x"}, "lease-2", now=now)
    store.claim("seo", lease_seconds=1, now=now)
    assert store.claim("seo", lease_seconds=1, now=now + timedelta(seconds=2)) is None
    assert store.get(task.task_id).status is TaskStatus.FAILED


def test_illegal_status_transition_is_rejected(tmp_path):
    store = TaskStore(tmp_path / "tasks.sqlite")
    task = store.submit("seo", "keyword_brief", {"seed_topic": "x"}, "state-1")
    with pytest.raises(ValueError, match="invalid task transition"):
        store.transition(task.task_id, TaskStatus.VERIFIED)

import json
from unittest.mock import patch
from urllib.error import HTTPError, URLError

import pytest

from ultron.task_events import build_task_event, send_task_event


def test_build_task_event_preserves_identity_and_audit_fields():
    event = build_task_event(
        "TASK_STARTED", "nova", "42", "run-1", 1, "RUNNING",
        result_summary="Synthetic opportunity review started",
    )

    assert event["schema_version"] == 1
    assert event["event_type"] == "TASK_STARTED"
    assert event["agent_id"] == "nova"
    assert event["task_id"] == "42"
    assert event["run_id"] == "run-1"
    assert event["external_actions_performed"] is False
    assert event["event_id"]


@pytest.mark.parametrize("event_type", ["UNKNOWN", "", None])
def test_build_task_event_rejects_unknown_event_type(event_type):
    with pytest.raises(ValueError, match="unsupported task event type"):
        build_task_event(event_type, "nova", "42", "run-1", 1, "RUNNING")


def test_build_task_event_rejects_oversized_summary():
    with pytest.raises(ValueError, match="size limit"):
        build_task_event(
            "TASK_COMPLETED", "finance", "42", "run-1", 1, "COMPLETED",
            result_summary="x" * 501,
        )


def test_send_task_event_posts_json_to_make_webhook():
    event = build_task_event("TASK_FAILED", "forge", "43", "run-2", 1, "FAILED")

    class Response:
        status = 200
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False

    with patch("urllib.request.urlopen", return_value=Response()) as send:
        send_task_event(event, "https://hook.eu1.make.com/test-token")

    request = send.call_args.args[0]
    assert request.get_method() == "POST"
    assert json.loads(request.data.decode("utf-8")) == event


def test_send_task_event_fails_closed_without_webhook(monkeypatch):
    monkeypatch.delenv("ULTRON_TASK_EVENTS_WEBHOOK_URL", raising=False)
    with pytest.raises(RuntimeError, match="not configured"):
        send_task_event({"event_type": "TASK_STARTED"})


def test_send_task_event_rejects_non_make_endpoint():
    with pytest.raises(ValueError, match="Make webhook URL"):
        send_task_event({"event_type": "TASK_STARTED"}, "https://example.com/hook")


def test_send_task_event_does_not_retry_permanent_http_error():
    error = HTTPError("https://hook.eu1.make.com/test", 400, "bad request", {}, None)
    with (
        patch("urllib.request.urlopen", side_effect=error) as send,
        pytest.raises(RuntimeError, match="HTTP 400"),
    ):
        send_task_event({"event_type": "TASK_FAILED"}, "https://hook.eu1.make.com/test")
    assert send.call_count == 1


def test_send_task_event_classifies_network_failure_without_leaking_url():
    with (
        patch("urllib.request.urlopen", side_effect=URLError("offline")),
        pytest.raises(RuntimeError, match="delivery failed") as raised,
    ):
        send_task_event({"event_type": "TASK_FAILED"}, "https://hook.eu1.make.com/private-token")
    assert "private-token" not in str(raised.value)

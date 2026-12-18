from unittest.mock import patch
from urllib.error import URLError

import pytest

from ultron.github_queue import GitHubAPIError, GitHubQueue


def test_issue_queue_ignores_untrusted_authors_and_pull_requests():
    queue = GitHubQueue("token", "owner/repo")
    queue._request = lambda method, path: [
        {
            "number": 1,
            "author_association": "OWNER",
            "labels": [{"name": "agent:finance"}, {"name": "status:ready"}],
        },
        {
            "number": 2,
            "author_association": "CONTRIBUTOR",
            "labels": [{"name": "agent:finance"}, {"name": "status:ready"}],
        },
        {
            "number": 3,
            "author_association": "COLLABORATOR",
            "pull_request": {},
            "labels": [{"name": "agent:finance"}, {"name": "status:ready"}],
        },
        {
            "number": 4,
            "author_association": "MEMBER",
            "labels": [{"name": "agent:finance"}, {"name": "status:ready"}],
        },
    ]
    issues = queue.list_issues("FINANCE_CONTROL", "ready")
    assert [issue["number"] for issue in issues] == [1, 4]


def test_issue_queue_rejects_issues_with_multiple_agent_labels():
    queue = GitHubQueue("token", "owner/repo")
    queue._request = lambda method, path: [
        {
            "number": 10,
            "author_association": "OWNER",
            "labels": [{"name": "agent:finance"}, {"name": "status:ready"}],
        },
        {
            "number": 11,
            "author_association": "OWNER",
            "labels": [
                {"name": "agent:finance"},
                {"name": "agent:sales"},
                {"name": "status:ready"},
            ],
        },
    ]

    issues = queue.list_issues("FINANCE_CONTROL", "ready")

    assert [issue["number"] for issue in issues] == [10]


def test_core_agent_polls_all_legacy_capability_labels():
    queue = GitHubQueue("token", "owner/repo")
    requested = []

    def fake_request(method, path):
        requested.append(path)
        if "agent%3Asales" in path or "agent:sales" in path:
            return [{"number": 21, "author_association": "OWNER", "labels": [{"name": "agent:sales"}, {"name": "status:ready"}]}]
        return []

    queue._request = fake_request
    issues = queue.list_issues("REVENUE", "ready")

    assert [issue["number"] for issue in issues] == [21]
    assert len(requested) == 5


def test_core_agent_rejects_unknown_worker_identity():
    import pytest

    queue = GitHubQueue("token", "owner/repo")
    with pytest.raises(ValueError, match="unknown ULTRON agent or specialist"):
        queue.list_issues("UNKNOWN_WORKER", "ready")


def test_issue_queue_accepts_only_github_actions_child_with_trusted_parent():
    queue = GitHubQueue("token", "owner/repo")
    requested = []

    def fake_request(method, path, payload=None):
        requested.append((method, path))
        if path.startswith("/issues?"):
            return [{
                "number": 99,
                "author_association": "BOT",
                "user": {"login": "github-actions[bot]"},
                "body": "<!-- ULTRON_DELEGATED_FROM:42 -->",
                "labels": [{"name": "agent:finance"}, {"name": "status:ready"}],
            }]
        if path == "/issues/42":
            return {"number": 42, "author_association": "OWNER"}
        return []

    queue._request = fake_request

    issues = queue.list_issues("FINANCE_CONTROL", "ready")

    assert [issue["number"] for issue in issues] == [99]
    assert ("GET", "/issues/42") in requested


def test_queue_does_not_retry_non_idempotent_issue_creation():
    queue = GitHubQueue("token", "owner/repo")
    with patch("urllib.request.urlopen", side_effect=URLError("connection reset")) as send, pytest.raises(
        GitHubAPIError, match="request failed"
    ):
        queue._request("POST", "/issues", {"title": "child task"})

    assert send.call_count == 1


def test_issue_queue_reads_all_pages_for_each_capability_label():
    queue = GitHubQueue("token", "owner/repo")
    requested = []

    def fake_request(method, path):
        requested.append(path)
        if "agent%3Anova" in path:
            if "page=1" in path:
                return [
                    {
                        "number": number,
                        "author_association": "OWNER",
                        "labels": [{"name": "agent:nova"}, {"name": "status:ready"}],
                    }
                    for number in range(1, 101)
                ]
            if "page=2" in path:
                return [{
                    "number": 101,
                    "author_association": "OWNER",
                    "labels": [{"name": "agent:nova"}, {"name": "status:ready"}],
                }]
        return []

    queue._request = fake_request
    issues = queue.list_issues("REVENUE", "ready")

    assert len(issues) == 101
    assert [issue["number"] for issue in issues][-1] == 101
    assert any("page=2" in path for path in requested)

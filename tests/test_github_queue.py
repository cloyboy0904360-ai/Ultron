from ultron.github_queue import GitHubQueue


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
    issues = queue.list_issues("finance", "ready")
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

    issues = queue.list_issues("finance", "ready")

    assert [issue["number"] for issue in issues] == [10]


def test_individual_agent_polls_only_its_exact_label():
    queue = GitHubQueue("token", "owner/repo")
    requested = []

    def fake_request(method, path):
        requested.append(path)
        if "agent%3Aseo" in path or "agent:seo" in path:
            return [{"number": 21, "author_association": "OWNER", "labels": [{"name": "agent:seo"}, {"name": "status:ready"}]}]
        return []

    queue._request = fake_request
    issues = queue.list_issues("seo", "ready")

    assert [issue["number"] for issue in issues] == [21]
    assert len(requested) == 1


def test_queue_rejects_unknown_worker_identity():
    import pytest

    queue = GitHubQueue("token", "owner/repo")
    with pytest.raises(KeyError, match="unknown agent"):
        queue.list_issues("not-a-worker", "ready")


def test_issue_queue_accepts_only_marked_ultron_handoff_bot_tasks():
    queue = GitHubQueue("token", "owner/repo")
    queue._request = lambda method, path: [
        {
            "number": 31,
            "author_association": "BOT",
            "user": {"login": "github-actions[bot]"},
            "body": "<!-- ULTRON_HANDOFF_KEY abc123 -->",
            "labels": [{"name": "agent:pm"}, {"name": "status:ready"}],
        },
        {
            "number": 32,
            "author_association": "BOT",
            "user": {"login": "other-bot[bot]"},
            "body": "<!-- ULTRON_HANDOFF_KEY abc123 -->",
            "labels": [{"name": "agent:pm"}, {"name": "status:ready"}],
        },
    ]
    issues = queue.list_issues("pm", "ready")
    assert [issue["number"] for issue in issues] == [31]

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
    with pytest.raises(ValueError, match="unknown ULTRON core agent"):
        queue.list_issues("NOVA", "ready")



def test_issue_queue_fetches_one_explicit_issue_number():
    queue = GitHubQueue("token", "owner/repo")
    requested = []
    expected = {
        "number": 123,
        "state": "open",
        "author_association": "OWNER",
        "labels": [{"name": "agent:forge"}, {"name": "status:ready"}],
    }

    def fake_request(method, path):
        requested.append((method, path))
        return expected

    queue._request = fake_request

    assert queue.get_issue(123) == expected
    assert requested == [("GET", "/issues/123")]


def test_issue_queue_rejects_multiple_status_labels():
    queue = GitHubQueue("token", "owner/repo")
    queue._request = lambda method, path: [
        {
            "number": 20,
            "author_association": "OWNER",
            "labels": [
                {"name": "agent:finance"},
                {"name": "status:ready"},
                {"name": "status:running"},
            ],
        },
        {
            "number": 21,
            "author_association": "OWNER",
            "labels": [
                {"name": "agent:finance"},
                {"name": "status:ready"},
            ],
        },
    ]

    issues = queue.list_issues("FINANCE_CONTROL", "ready")

    assert [issue["number"] for issue in issues] == [21]


def test_issue_queue_reads_all_comment_pages_for_approval_audit():
    queue = GitHubQueue("token", "owner/repo")
    requested = []

    def fake_request(method, path):
        requested.append(path)
        if path.endswith("page=1"):
            return [{"id": i} for i in range(100)]
        if path.endswith("page=2"):
            return [{"id": 100}]
        return []

    queue._request = fake_request
    comments = queue.comments(55)

    assert len(comments) == 101
    assert requested == [
        "/issues/55/comments?per_page=100&page=1",
        "/issues/55/comments?per_page=100&page=2",
    ]


def test_department_queue_selects_only_exact_profile_department_and_status():
    queue = GitHubQueue("token", "owner/repo")
    requested = []

    def fake_request(method, path):
        requested.append(path)
        return [
            {"number": 31, "author_association": "OWNER", "labels": [
                {"name": "agent:nova"}, {"name": "department:research"}, {"name": "status:ready"}
            ]},
            {"number": 32, "author_association": "OWNER", "labels": [
                {"name": "agent:nova"}, {"name": "department:marketing"}, {"name": "status:ready"}
            ]},
            {"number": 33, "author_association": "OWNER", "labels": [
                {"name": "agent:sales"}, {"name": "department:research"}, {"name": "status:ready"}
            ]},
        ]

    queue._request = fake_request
    issues = queue.list_department_issues("nova", "research", "ready")
    assert [issue["number"] for issue in issues] == [31]
    assert "agent%3Anova,department%3Aresearch,status%3Aready" in requested[0]


def test_core_queue_does_not_consume_department_owned_tasks():
    queue = GitHubQueue("token", "owner/repo")
    queue._request = lambda method, path: [
        {"number": 41, "author_association": "OWNER", "labels": [
            {"name": "agent:nova"}, {"name": "department:marketing"}, {"name": "status:ready"}
        ]},
        {"number": 42, "author_association": "OWNER", "labels": [
            {"name": "agent:nova"}, {"name": "status:ready"}
        ]},
    ]
    issues = queue.list_issues("REVENUE", "ready")
    assert [issue["number"] for issue in issues] == [42]


def test_department_queue_can_create_its_first_persisted_work_item():
    queue = GitHubQueue("token", "owner/repo")
    calls = []
    queue._request = lambda method, path, payload=None: calls.append((method, path, payload)) or {
        "number": 91, "title": "NOVA / Marketing", "labels": payload["labels"]
    }
    issue = queue.create_department_issue(
        "nova", "marketing", "Prepare AIRWISE UK promotional drafts", "task body"
    )
    assert issue["number"] == 91
    method, path, payload = calls[0]
    assert method == "POST" and path == "/issues"
    assert payload["labels"] == [
        "agent:nova", "department:marketing", "status:ready"
    ]


def test_department_queue_rejects_invalid_issue_identity():
    import pytest

    queue = GitHubQueue("token", "owner/repo")
    with pytest.raises(ValueError, match="unknown specialist profile"):
        queue.create_department_issue("not-a-profile", "marketing", "title", "body")


def test_only_marked_ultron_department_bot_issues_are_trusted():
    from ultron.github_queue import is_trusted_issue_author

    assert is_trusted_issue_author({
        "author_association": "NONE",
        "user": {"login": "github-actions[bot]"},
        "body": "<!-- ULTRON_DEPARTMENT_TASK profile=nova department=marketing -->",
    })
    assert not is_trusted_issue_author({
        "author_association": "NONE",
        "user": {"login": "github-actions[bot]"},
        "body": "unmarked automated task",
    })

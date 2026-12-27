"""GitHub Issues-backed durable queue for ULTRON workers (stdlib only)."""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from ultron.agents import AGENT_LABELS


class GitHubAPIError(RuntimeError):
    pass


class GitHubQueue:
    def __init__(self, token: str, repository: str, api_url: str = "https://api.github.com"):
        if not token or "/" not in repository:
            raise ValueError("GITHUB_TOKEN and owner/repository are required")
        self.token = token
        self.repository = repository
        self.api_url = api_url.rstrip("/")

    @classmethod
    def from_environment(cls) -> GitHubQueue:
        return cls(
            token=os.environ.get("GITHUB_TOKEN", ""),
            repository=os.environ.get("GITHUB_REPOSITORY", ""),
            api_url=os.environ.get("GITHUB_API_URL", "https://api.github.com"),
        )

    def _request(self, method: str, path: str, payload: Any = None) -> Any:
        url = f"{self.api_url}/repos/{self.repository}{path}"
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        for attempt in range(3):
            request = urllib.request.Request(
                url, data=body, method=method,
                headers={
                    "Accept": "application/vnd.github+json",
                    "Authorization": f"Bearer {self.token}",
                    "X-GitHub-Api-Version": "2022-11-28",
                    "Content-Type": "application/json",
                    "User-Agent": "ULTRON-GitHub-Agent-Runtime",
                },
            )
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    raw = response.read()
                    return json.loads(raw.decode("utf-8")) if raw else None
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="replace")[:500]
                if exc.code in (429, 500, 502, 503, 504) and attempt < 2:
                    time.sleep(2 ** attempt)
                    continue
                raise GitHubAPIError(f"GitHub API returned {exc.code}: {detail}") from exc
            except (urllib.error.URLError, TimeoutError) as exc:
                if attempt < 2:
                    time.sleep(2 ** attempt)
                    continue
                raise GitHubAPIError(f"GitHub API request failed: {exc}") from exc
        raise GitHubAPIError("GitHub API request exhausted retries")

    def list_issues(self, agent: str, status: str) -> list[dict[str, Any]]:
        core_agent = agent.upper()
        if core_agent not in AGENT_LABELS:
            raise ValueError("unknown ULTRON core agent")
        if status.lower() not in {"ready", "running", "blocked", "failed"}:
            raise ValueError("unsupported ULTRON queue status")
        eligible_by_number: dict[int, dict[str, Any]] = {}
        for agent_label in AGENT_LABELS[core_agent]:
            labels = urllib.parse.quote(f"{agent_label},status:{status.lower()}", safe=",")
            issues = self._request("GET", f"/issues?state=open&labels={labels}&per_page=100")
            for item in issues:
                if "pull_request" in item or not is_trusted_issue_author(item):
                    continue
                issue_labels = [
                    label.get("name", "")
                    for label in item.get("labels", [])
                    if isinstance(label, dict)
                ]
                agent_labels = [name for name in issue_labels if name.startswith("agent:")]
                status_labels = [name for name in issue_labels if name.startswith("status:")]
                department_labels = [name for name in issue_labels if name.startswith("department:")]
                if department_labels:
                    continue
                if len(agent_labels) != 1 or agent_labels[0] not in AGENT_LABELS[core_agent]:
                    continue
                if status_labels != [f"status:{status.lower()}"]:
                    continue
                eligible_by_number[item["number"]] = item
        return list(eligible_by_number.values())

    def list_department_issues(self, profile_id: str, department: str, status: str) -> list[dict[str, Any]]:
        """Fetch one exact specialist/department queue without crossing lane boundaries."""
        from ultron.ai_adapter import ALLOWED_PROFILES_BY_AGENT
        from ultron.department_lanes import DEPARTMENTS

        if not isinstance(profile_id, str) or not profile_id.strip():
            raise ValueError("profile id must be a non-empty string")
        if department not in DEPARTMENTS:
            raise ValueError("unknown ULTRON department")
        if status.lower() not in {"ready", "running", "blocked"}:
            raise ValueError("unsupported ULTRON queue status")
        owners = {
            profile: core
            for core, profiles in ALLOWED_PROFILES_BY_AGENT.items()
            for profile in profiles
        }
        if profile_id not in owners:
            raise ValueError("unknown specialist profile")
        labels = urllib.parse.quote(
            f"agent:{profile_id},department:{department},status:{status.lower()}",
            safe=",",
        )
        items = self._request(
            "GET", f"/issues?state=open&labels={labels}&per_page=100"
        )
        eligible = []
        for item in items:
            if "pull_request" in item or not is_trusted_issue_author(item):
                continue
            names = [
                label.get("name", "")
                for label in item.get("labels", [])
                if isinstance(label, dict)
            ]
            if names.count(f"agent:{profile_id}") != 1:
                continue
            if names.count(f"department:{department}") != 1:
                continue
            if [name for name in names if name.startswith("agent:")] != [f"agent:{profile_id}"]:
                continue
            if [name for name in names if name.startswith("department:")] != [f"department:{department}"]:
                continue
            if [name for name in names if name.startswith("status:")] != [f"status:{status.lower()}"]:
                continue
            eligible.append(item)
        return eligible

    def ensure_labels(self, labels: list[str]) -> None:
        """Create missing queue labels once; existing labels are left unchanged."""
        if not hasattr(self, "_ensured_labels"):
            self._ensured_labels: set[str] = set()
        for label in labels:
            if label in self._ensured_labels:
                continue
            path = f"/labels/{urllib.parse.quote(label, safe='')}"
            try:
                self._request("GET", path)
            except GitHubAPIError as exc:
                if "returned 404" not in str(exc):
                    raise
                self._request("POST", "/labels", {
                    "name": label,
                    "color": "1D76DB",
                    "description": "ULTRON specialist department queue",
                })
            self._ensured_labels.add(label)

    def create_department_issue(
        self, profile_id: str, department: str, title: str, body: str
    ) -> dict[str, Any]:
        """Create one durable task in an exact specialist/department queue."""
        from ultron.ai_adapter import ALLOWED_PROFILES_BY_AGENT
        from ultron.department_lanes import DEPARTMENTS

        known_profiles = {
            profile for profiles in ALLOWED_PROFILES_BY_AGENT.values() for profile in profiles
        }
        if profile_id not in known_profiles:
            raise ValueError("unknown specialist profile")
        if department not in DEPARTMENTS:
            raise ValueError("unknown ULTRON department")
        if not isinstance(title, str) or not title.strip():
            raise ValueError("department task title must be non-empty")
        if not isinstance(body, str) or not body.strip():
            raise ValueError("department task body must be non-empty")
        payload = {
            "title": title.strip()[:200],
            "body": body,
            "labels": [
                f"agent:{profile_id}", f"department:{department}", "status:ready"
            ],
        }
        issue = self._request("POST", "/issues", payload)
        if not isinstance(issue, dict) or not isinstance(issue.get("number"), int):
            raise GitHubAPIError("GitHub API did not return a created department task")
        return issue

    def get_issue(self, issue_number: int) -> dict[str, Any]:
        if not isinstance(issue_number, int) or issue_number < 1:
            raise ValueError("issue number must be a positive integer")
        issue = self._request("GET", f"/issues/{issue_number}")
        if not isinstance(issue, dict):
            raise GitHubAPIError("GitHub API returned an invalid issue record")
        return issue

    def comments(self, issue_number: int) -> list[dict[str, Any]]:
        """Fetch the complete comment history; approval/audit checks must not truncate."""
        comments: list[dict[str, Any]] = []
        page = 1
        while True:
            batch = self._request(
                "GET", f"/issues/{issue_number}/comments?per_page=100&page={page}"
            )
            if not isinstance(batch, list):
                raise GitHubAPIError("GitHub API returned an invalid issue comment page")
            comments.extend(batch)
            if len(batch) < 100:
                return comments
            page += 1

    def add_comment(self, issue_number: int, body: str) -> None:
        self._request("POST", f"/issues/{issue_number}/comments", {"body": body})

    def find_opportunity_issue(self, opportunity_id: str) -> dict[str, Any] | None:
        """Find a prior NOVA dashboard issue, including closed records, by stable ID."""
        if not isinstance(opportunity_id, str) or not opportunity_id.strip():
            raise ValueError("opportunity_id must be non-empty")
        marker = f"<!-- NOVA_OPPORTUNITY_ID: {opportunity_id} -->"
        for page in range(1, 11):
            issues = self._request(
                "GET", f"/issues?state=all&labels=agent%3Anova&per_page=100&page={page}"
            )
            if not isinstance(issues, list):
                raise GitHubAPIError("GitHub API returned an invalid issue list")
            for issue in issues:
                if marker in str(issue.get("body", "")):
                    return issue
            if len(issues) < 100:
                return None
        raise GitHubAPIError("NOVA deduplication scan exceeded 1,000 issues")

    def create_issue(self, title: str, body: str, labels: list[str]) -> dict[str, Any]:
        """Create one public-metadata dashboard issue; callers must exclude private data."""
        if not title.strip() or not body.strip():
            raise ValueError("issue title and body must be non-empty")
        if set(labels) != {"agent:nova", "status:ready"}:
            raise ValueError("discovery issues require exactly agent:nova and status:ready")
        issue = self._request(
            "POST", "/issues", {"title": title, "body": body, "labels": labels}
        )
        if not isinstance(issue, dict) or not isinstance(issue.get("number"), int):
            raise GitHubAPIError("GitHub API did not return a created issue")
        return issue

    def set_status(self, issue: dict[str, Any], status: str) -> None:
        labels = [label["name"] for label in issue.get("labels", [])]
        labels = [name for name in labels if not name.startswith("status:")]
        labels.append(f"status:{status.lower()}")
        self._request("PATCH", f"/issues/{issue['number']}", {"labels": labels})


def is_trusted_issue_author(issue: dict[str, Any]) -> bool:
    """Trust humans by association, or only our marked GitHub Actions discovery bot."""
    if issue.get("author_association") in {"OWNER", "COLLABORATOR", "MEMBER"}:
        return True
    user = issue.get("user")
    return (
        isinstance(user, dict)
        and user.get("login") == "github-actions[bot]"
        and any(marker in str(issue.get("body", "")) for marker in (
            "<!-- ULTRON_DISCOVERY_SOURCE: govuk-find-a-job -->",
            "<!-- ULTRON_DISCOVERY_SOURCE: devitjobs-uk -->",
            "<!-- ULTRON_DEPARTMENT_TASK ",
        ))
    )

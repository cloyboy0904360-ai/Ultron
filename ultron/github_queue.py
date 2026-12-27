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
        if status.lower() not in {"ready", "running", "blocked"}:
            raise ValueError("unsupported ULTRON queue status")
        trusted = {"OWNER", "COLLABORATOR", "MEMBER"}
        eligible_by_number: dict[int, dict[str, Any]] = {}
        for agent_label in AGENT_LABELS[core_agent]:
            labels = urllib.parse.quote(f"{agent_label},status:{status.lower()}", safe=",")
            issues = self._request("GET", f"/issues?state=open&labels={labels}&per_page=100")
            for item in issues:
                if "pull_request" in item or item.get("author_association") not in trusted:
                    continue
                issue_labels = [
                    label.get("name", "")
                    for label in item.get("labels", [])
                    if isinstance(label, dict)
                ]
                agent_labels = [name for name in issue_labels if name.startswith("agent:")]
                status_labels = [name for name in issue_labels if name.startswith("status:")]
                if len(agent_labels) != 1 or agent_labels[0] not in AGENT_LABELS[core_agent]:
                    continue
                if status_labels != [f"status:{status.lower()}"]:
                    continue
                eligible_by_number[item["number"]] = item
        return list(eligible_by_number.values())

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

    def set_status(self, issue: dict[str, Any], status: str) -> None:
        labels = [label["name"] for label in issue.get("labels", [])]
        labels = [name for name in labels if not name.startswith("status:")]
        labels.append(f"status:{status.lower()}")
        self._request("PATCH", f"/issues/{issue['number']}", {"labels": labels})

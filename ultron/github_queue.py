"""GitHub Issues-backed durable queue for ULTRON workers (stdlib only)."""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from ultron.agents import AGENT_LABELS, SPECIALIST_REGISTRY
from ultron.delegation import (
    DelegatedTask,
    delegated_agent_label,
    delegation_idempotency_key,
    make_delegated_issue_body,
)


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
        retry_safe = method.upper() in {"GET", "PATCH"}
        max_attempts = 3 if retry_safe else 1
        for attempt in range(max_attempts):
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
                if retry_safe and exc.code in (408, 429, 500, 502, 503, 504) and attempt < max_attempts - 1:
                    time.sleep(2 ** attempt)
                    continue
                raise GitHubAPIError(f"GitHub API returned {exc.code}: {detail}") from exc
            except (urllib.error.URLError, TimeoutError) as exc:
                if retry_safe and attempt < max_attempts - 1:
                    time.sleep(2 ** attempt)
                    continue
                raise GitHubAPIError(
                    "GitHub API request failed; retry suppressed for non-idempotent operation"
                    if not retry_safe else f"GitHub API request failed: {exc}"
                ) from None
        raise GitHubAPIError("GitHub API request exhausted safe retries")

    def _trusted_author(self, issue: dict[str, Any]) -> bool:
        trusted = {"OWNER", "COLLABORATOR", "MEMBER"}
        association = issue.get("author_association")
        if association in trusted:
            return True
        user = issue.get("user") or {}
        if association != "BOT" or user.get("login") != "github-actions[bot]":
            return False
        match = re.search(r"<!-- ULTRON_DELEGATED_FROM:(\d+) -->", issue.get("body", ""))
        if not match:
            return False
        parent = self._request("GET", f"/issues/{int(match.group(1))}")
        return (
            isinstance(parent, dict)
            and "pull_request" not in parent
            and parent.get("author_association") in trusted
        )

    def list_issues(self, agent: str, status: str) -> list[dict[str, Any]]:
        specialist_id = agent.lower()
        if specialist_id in SPECIALIST_REGISTRY:
            allowed_labels = (SPECIALIST_REGISTRY[specialist_id]["label"],)
        else:
            core_agent = agent.upper()
            if core_agent not in AGENT_LABELS:
                raise ValueError("unknown ULTRON agent or specialist")
            allowed_labels = AGENT_LABELS[core_agent]
        eligible_by_number: dict[int, dict[str, Any]] = {}
        for agent_label in allowed_labels:
            labels = urllib.parse.quote(f"{agent_label},status:{status.lower()}", safe=",")
            page = 1
            while True:
                issues = self._request(
                    "GET",
                    f"/issues?state=open&labels={labels}&per_page=100&page={page}",
                )
                if not isinstance(issues, list):
                    raise GitHubAPIError("GitHub Issues queue returned an unexpected response")
                for item in issues:
                    if "pull_request" in item or not self._trusted_author(item):
                        continue
                    issue_labels = [
                        label.get("name", "")
                        for label in item.get("labels", [])
                        if isinstance(label, dict)
                    ]
                    agent_labels = [name for name in issue_labels if name.startswith("agent:")]
                    if len(agent_labels) != 1 or agent_labels[0] not in allowed_labels:
                        continue
                    eligible_by_number[item["number"]] = item
                if len(issues) < 100:
                    break
                page += 1
        return list(eligible_by_number.values())

    def create_delegated_task(self, parent_issue: int, task: DelegatedTask) -> dict[str, Any]:
        """Create or recover one child issue using a stable idempotency key."""
        if type(parent_issue) is not int or parent_issue < 1:
            raise ValueError("parent issue number must be a positive integer")
        key = delegation_idempotency_key(parent_issue, task)
        label = delegated_agent_label(task)
        encoded_label = urllib.parse.quote(label, safe="")
        page = 1
        while True:
            existing = self._request(
                "GET",
                f"/issues?state=all&labels={encoded_label}&per_page=100&page={page}",
            )
            if not isinstance(existing, list):
                raise GitHubAPIError("GitHub delegated-task lookup returned an unexpected response")
            for issue in existing:
                if (
                    "pull_request" not in issue
                    and self._trusted_author(issue)
                    and f"<!-- ULTRON_DELEGATION_KEY:{key} -->" in issue.get("body", "")
                ):
                    return issue
            if len(existing) < 100:
                break
            page += 1
        return self._request("POST", "/issues", {
            "title": f"ULTRON delegated: {task.operation} (from #{parent_issue})",
            "body": make_delegated_issue_body(parent_issue, task),
            "labels": [label, "status:ready"],
        })

    def comments(self, issue_number: int) -> list[dict[str, Any]]:
        return self._request("GET", f"/issues/{issue_number}/comments?per_page=100")

    def add_comment(self, issue_number: int, body: str) -> None:
        self._request("POST", f"/issues/{issue_number}/comments", {"body": body})

    def set_status(self, issue: dict[str, Any], status: str) -> None:
        labels = [label["name"] for label in issue.get("labels", [])]
        labels = [name for name in labels if not name.startswith("status:")]
        labels.append(f"status:{status.lower()}")
        self._request("PATCH", f"/issues/{issue['number']}", {"labels": labels})

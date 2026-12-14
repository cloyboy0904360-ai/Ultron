# ULTRON Sixteen-Agent GitHub Actions Runtime

## Deployment model

The runtime schedules sixteen separate jobs every fifteen minutes. Each job receives one lowercase agent ID, polls only that agent's exact issue label, executes at most one bounded task, records evidence and exits. This is scheduled/event-driven execution, not a permanent 24/7 process.

## Independent workers

The matrix and issue-triggered workflow are defined in `.github/workflows/agent-runtime.yml`. Agent capability ownership is defined in `ultron/agent_registry.py`; deterministic handlers remain in `ultron/agents.py`.

Each issue uses:
- exactly one agent label, for example `agent:seo`;
- exactly one status label, initially `status:ready`;
- one fenced `ultron-task` JSON block containing exactly `operation` and `input`;
- an author association accepted by the queue, or a verified ULTRON-generated handoff marker for a GitHub Actions bot issue.

Example:

```ultron-task
{
  "operation": "keyword_brief",
  "input": {
    "seed_topic": "UK pet travel accessories",
    "audience": "UK dog owners"
  }
}
```

The worker checks the individual agent's capability allowlist before calling the existing deterministic handler. It writes a run ID, attempt number, command metadata, operation output or failure record, and timestamps to the issue.

## Lifecycle and recovery

READY -> RUNNING -> VERIFIED is the normal issue-worker path. A handler that reports missing evidence is BLOCKED. Invalid input or a disallowed operation is FAILED. Retries are bounded; stale issue leases can be reclaimed after thirty minutes.

The local SQLite runtime in `ultron/task_runtime.py` provides stronger atomic claims, idempotency and an append-only task event history for local or single-host execution. The GitHub Issues queue is the shared remote queue used by scheduled GitHub workers.

## Inter-agent handoffs

- Local tasks can create linked child tasks through `ultron/handoffs.py`.
- GitHub-backed tasks can create child issues through `ultron/github_handoffs.py`.
- Handoffs verify source and target permissions, carry a trace, reject cycles and stop at the configured hop limit.
- Child tasks use the target agent's own exact label and operation allowlist.
- GitHub bot-created handoffs are eligible for scheduled polling only when the internal handoff marker is present.

## Skills and Claude SDK

- Claude skills live in `.claude/skills/`; Codex project skills live in `.agents/skills/`.
- `ultron/claude_adapter.py` builds `ClaudeAgentOptions` with `cwd`, `setting_sources=["user","project"]`, exact skill names and the agent's safe tool allowlist.
- `ultron/skills.py` rejects wildcard suffixes and validates exact names. Codex installer commands are prepared for review but never executed automatically.
- No paid inference provider is configured. The core worker continues to use deterministic handlers unless an operator separately configures and authorizes a model runtime.

## Heartbeat and watchdog

- Every worker writes an agent-specific heartbeat summary to the GitHub Actions run.
- When the `ULTRON_HEARTBEAT_URL` secret is configured, the worker also sends a bounded-retry heartbeat to the Make webhook.
- `.github/workflows/agent-watchdog.yml` runs every thirty minutes with `actions:read` and `contents:read` permissions.
- `ultron/watchdog.py` reads recent scheduled/manual workflow jobs and reports ONLINE, RUNNING, FAILED, STALE or UNKNOWN for all sixteen agents.
- A heartbeat proves a worker run was observed; it does not prove the agent completed a task.

## Security and approvals

- Runtime workflow permissions are limited to `contents:read` and `issues:write`; the watchdog uses `actions:read` and `contents:read`.
- The issue worker performs deterministic draft/check operations only.
- No spending, payments, refunds, supplier orders, dispatch, external customer messages, publishing, merge or deployment is permitted.
- Secrets must never appear in issue bodies, skill files, logs or source code.

## Acceptance gate

The feature branch must pass:
- `ruff check .`
- `pytest -q`
- `python scripts/validate_repository.py`

Then verify controlled tasks for all sixteen identities, a cross-agent handoff, duplicate delivery, lease recovery, failure paths, and watchdog reporting. The optional Make webhook and Claude SDK must be tested in the user's configured environment before being marked connected or live.

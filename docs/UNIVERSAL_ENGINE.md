# ULTRON Universal Task Engine

## Operating model

The universal engine performs one bounded selection per invocation:

1. Read READY issues from the existing core queues.
2. Accept only trusted, open issues with exactly one stream, priority, and agent label.
3. Select the globally highest-priority task (P0 before P1, P2, P3; oldest first within a priority).
4. Delegate that one issue to the existing `AgentWorker`.
5. Preserve the worker's existing authority, approval, retry, lease, and audit rules.

A blocked or malformed issue is skipped; it does not prevent eligible work in another stream from being selected. This selector does not itself make a blocked task executable.

## Independent income-stream identities

Each task issue must carry exactly one `stream:<id>` label and one `priority:P0` through `priority:P3` label, alongside exactly one allowed agent label and `status:ready`.

| Stream ID | Core worker | Allowed example specialist labels |
| --- | --- | --- |
| `airwise_uk` | COMMERCE | `agent:product`, `agent:sourcing`, `agent:pricing` |
| `trucks_ai` | COMMERCE | `agent:pixel`, `agent:product` |
| `airwise_agency` | REVENUE | `agent:sales`, `agent:growth`, `agent:seo` |
| `builderflow_ai` | REVENUE | `agent:sales`, `agent:growth`, `agent:seo` |
| `remote_employment` | REVENUE | `agent:nova` |

The stream label is the independent business queue identity. The core worker label is the technical execution route. Sharing a core worker does not merge stream identity or history. The mapping above matches `ultron/universal_engine.py` and the current allowlist in `ultron/agents.py`.

## Invocation

The Python entry point is `UniversalTaskEngine(queue).run_once(dry_run=True)`. Dry-run is the default. Set `dry_run=False` only from an approved runtime after the private approval store, concurrency controls, and release gates are verified. One call processes at most one selected issue.

The engine is not yet wired into the scheduled production workflow. Existing schedules and worker workflows remain unchanged until the new selector, global lock, state persistence, and recovery behavior pass CI and the release gate.

## Browser agents

`BrowserAgentGateway` defines a fail-closed adapter boundary. Without an explicitly injected adapter that health-checks a user-authorized browser session, it reports BLOCKED and refuses session access.

This repository currently has no verified bridge from GitHub Actions workers to the user's logged-in ChatGPT/desktop browser session. The ChatGPT Browser/Work session is not automatically available inside GitHub Actions. Do not place browser passwords, cookies, session exports, or personal account tokens in public issues or source code. A real adapter requires an explicitly authorized, secure session handoff and least-privilege scope; until then browser execution is NOT VERIFIED.

## Release conditions

Do not enable unattended execution until all of the following are independently evidenced:

- CI passes for the universal selector and all five stream routes.
- Each stream has a non-sensitive synthetic task that is selected and delegated to the correct core worker.
- A global concurrency lock prevents two scheduled invocations selecting the same task.
- Durable state, retries, stale-lease recovery, and failure isolation are tested.
- Private approval storage is available for restricted actions; public issue comments are not a substitute.
- Browser adapter has a verified authorized session, policy scope, audit trail, and safe failure path.
- Monitoring, rollback, and the existing production release gate pass.

No paid browser provider, subscription, credit, or service is required or authorized by this implementation.

# ULTRON Sixteen-Agent Operating Network

## Operating model

ULTRON CORE coordinates sixteen independently addressable worker identities. The four historical groups are policy domains only; they do not merge identities or grant group-wide permissions.

| Policy group | Independent agents | Individual responsibility |
|---|---|---|
| REVENUE | NOVA, SALES, SEO, GROWTH, CUSTOMER | Objective breakdown, sales drafts, search briefs, zero-budget growth experiments, customer response drafts |
| COMMERCE | PRODUCT, SOURCING, PRICING, PIXEL, OPS | Product listings and quality, supplier evidence, unit economics, listing quality, fulfilment readiness |
| OPERATIONS | FORGE, PM, AUTOMATION | Engineering review, task sequencing, workflow reliability |
| FINANCE_CONTROL | FINANCE, GUARDIAN, ANALYTICS | Margin calculations, security gates, KPI reporting |

The canonical IDs are lowercase: `nova`, `sales`, `seo`, `growth`, `customer`, `product`, `sourcing`, `pricing`, `pixel`, `ops`, `forge`, `pm`, `automation`, `finance`, `guardian`, and `analytics`.

## Skills and model adapters

- Each agent has a separate project skill in `.claude/skills/ultron-<agent>/SKILL.md` and `.agents/skills/ultron-<agent>/SKILL.md`. NOVA, PM, FORGE and AUTOMATION also receive the shared `create-plan` skill.
- Codex additionally has the upstream Apache-2.0 `gh-address-comments` skill and its GitHub CLI helper script. It is Codex-only and requires a separately authenticated `gh` CLI.
- `ultron/agent_registry.py` assigns one exact skill name and a read-only tool allowlist to each agent.
- Claude Agent SDK configuration is in `ultron/claude_adapter.py`. It uses the project working directory, `setting_sources=["user","project"]`, exact skill names, and each agent's allowlisted tools. The SDK is optional and is not installed or authenticated by this repository.
- Codex discovers project skills from `.agents/skills/`. `ultron/skills.py` validates exact skill names and creates reviewable installer commands; it does not run third-party installers automatically.
- The supplied wildcard form such as `docs:*` is rejected. Use exact skill names or `"all"` in the Claude SDK where appropriate.
- The current default tool allowlist is `Read`, `Grep`, and `Glob`. Agents cannot edit files or run shell commands through the Claude adapter until a separately reviewed permission change is made.

## Task flow

- GitHub Issues are the shared remote queue for scheduled workers. Each issue must carry exactly one `agent:<id>` label and one lifecycle label such as `status:ready`.
- The issue body contains one fenced `ultron-task` JSON object with exactly `operation` and `input`.
- The GitHub worker resolves the individual agent, checks that agent's capability allowlist, executes the existing deterministic Python handler, and writes structured evidence.
- `ultron/task_runtime.py` provides a local SQLite queue with idempotency keys, atomic claims, leases, bounded retries, lifecycle transitions and an event history. `ultron/runtime.py` is its public submission/execution entrypoint.
- `ultron/handoffs.py` supports local child tasks. `ultron/github_handoffs.py` creates idempotent GitHub Issue handoffs with a bounded trace and cycle checks. The parent issue is paused while the target agent receives a separate ready child task.
- GitHub-generated handoff issues are eligible only when they carry ULTRON's internal handoff marker and are authored by `github-actions[bot]`.

## Heartbeat and monitoring

- The scheduled workflow runs sixteen independent worker jobs every fifteen minutes.
- Each worker writes an agent-specific heartbeat summary to its GitHub Actions run. Issue-triggered and scheduled runs share the same per-agent concurrency group to prevent overlapping claims. If `ULTRON_HEARTBEAT_URL` is configured, it also sends the same event to the Make webhook with bounded retries.
- `.github/workflows/agent-watchdog.yml` runs every thirty minutes. `ultron/watchdog.py` checks the latest worker jobs and reports ONLINE, RUNNING, FAILED, STALE or UNKNOWN for every identity.
- A successful heartbeat is not proof of task completion. Task completion still requires a result record and evidence.
- GitHub Actions is scheduled/event-driven, not a continuously resident 24/7 process.

## Safety and truthfulness

- The current handlers are deterministic Python functions. They are not sixteen independently reasoning LLM agents.
- Claude model execution is optional and remains unavailable until the SDK, model access and authentication are configured in the execution environment.
- Codex skill files are present in the repository; this does not prove a Codex runtime has loaded them.
- No spending, transfers, refunds, supplier orders, dispatch, customer messages, publishing, live payments, merges or deployments are permitted by the worker runtime.
- Missing access, approvals, stock evidence, tests or provider credentials must result in BLOCKED, AWAITING_APPROVAL, FAILED, NOT VERIFIED or ACCESS UNAVAILABLE—not simulated success.

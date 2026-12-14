# ULTRON 16-Agent Operating System Design

**Status:** Proposed implementation specification  
**Target branch:** `feature/ultron-16-agent-operating-system`  
**Base:** `main`

## Goal

Turn ULTRON from four deterministic worker groups into a governed operating system with sixteen independently addressable agent identities, shared task coordination, explicit agent-to-agent handoffs, skill discovery/loading, health monitoring, bounded retries, and verifiable execution evidence.

The system must not claim an agent is autonomous, online, or complete unless runtime evidence proves it.

## Agent identities

The sixteen existing identities remain first-class workers:

- REVENUE group: NOVA, SALES, SEO, GROWTH, CUSTOMER
- COMMERCE group: PRODUCT, SOURCING, PRICING, PIXEL, OPS
- OPERATIONS group: FORGE, PM, AUTOMATION
- FINANCE_CONTROL group: FINANCE, GUARDIAN, ANALYTICS

Each identity receives its own stable agent ID, capability allowlist, skill list, heartbeat identity, run history, and status. The four groups remain policy domains/orchestration boundaries, not substitutes for the sixteen workers.

## Architecture

1. **ULTRON CORE / coordinator** — validates task contracts, selects an eligible agent, checks permissions, manages dependencies and approvals, and verifies evidence before closing work.
2. **Agent registry** — declarative registry of all sixteen agents, their group, capabilities, permitted tools, required skills, and prohibited actions.
3. **Persistent queue** — GitHub Issues remain the durable remote queue in the first implementation because the existing runtime already uses them. A queue interface isolates the provider so a transactional store can be added later without changing agent logic.
4. **Execution engine** — one bounded task per worker invocation; idempotency keys, lease/attempt metadata, timeouts, retry ceilings, and structured outcomes.
5. **Message/handoff bus** — structured handoff records attached to the parent task or linked child issues. A receiving agent must explicitly accept a handoff; circular handoffs and unbounded chains are rejected.
6. **Skill registry and adapters** — a provider-neutral manifest records exact skill names and source locations. Claude Agent SDK uses its own `ClaudeAgentOptions` adapter with `setting_sources=["user","project"]` and exact skill names or `"all"`; Codex installation uses its own supported skill-installer flow. These mechanisms are not mixed. No wildcard-suffix skill names are allowed.
7. **Heartbeat and monitoring** — each worker emits a timestamped heartbeat with agent ID, runtime/run ID, status, queue depth where available, and last successful task. The scheduled controller detects stale workers and creates an alert/evidence record. An optional Make webhook is an additional sink, not the source of truth.
8. **Evidence ledger** — append-only run records capture task ID, agent ID, input fingerprint, skill/tool versions, timestamps, attempts, handoffs, output summary, test results, and verification status. Secrets and unnecessary customer data are excluded.
9. **Approval gateway** — external side effects remain blocked unless a task carries the required explicit approval and the specific connector/tool is enabled. No autonomous spending, transfers, refunds, supplier orders, customer messages, publishing, merging, or deployment.

## Execution lifecycle

`READY -> CLAIMED -> RUNNING -> HANDOFF (optional) -> VERIFYING -> VERIFIED`

Alternative terminal or holding states: `BLOCKED`, `AWAITING_APPROVAL`, `FAILED`, `PAUSED`. A task is never marked VERIFIED solely because a worker returned exit code zero; required acceptance evidence must be present and checked.

## Runtime and cost policy

- Default mode uses free repository-hosted execution and existing deterministic handlers where appropriate.
- LLM/provider adapters are optional and disabled unless a user-authorized, already-available provider is configured. No paid API, subscription, credit, or inference spend is introduced.
- GitHub Actions is scheduled/event-driven and not described as a permanent 24/7 process. Heartbeat freshness and missed-run detection are reported honestly.
- No secret values are stored in the repository, issue bodies, logs, or skill files.

## Delivery slices

1. **Foundation:** sixteen-agent registry, exact capability mapping, task contract, lifecycle states, permission boundaries, and compatibility tests.
2. **Coordination:** queue interface, leases, idempotency, structured handoffs, dependency checks, and bounded retries.
3. **Skills:** provider-neutral skill catalogue plus separate Claude and Codex adapters; exact-name validation and graceful unavailable-provider states.
4. **Operations:** per-agent heartbeat, watchdog, structured evidence ledger, failure alerts, and recovery tests.
5. **Acceptance:** controlled end-to-end tasks for all sixteen identities, failure-path tests, and a dashboard/status report. Production remains blocked until external integrations and scheduled recurrence are independently verified.

## Acceptance criteria

- All sixteen identities are separately selectable and independently permission-scoped.
- Every agent can receive a task, record its lease, execute only an allowed capability, and return structured evidence.
- A task can be handed to another agent with a traceable parent-child relationship and bounded handoff count.
- Duplicate triggers do not cause duplicate execution of the same task attempt.
- Expired leases can be recovered without silently losing task history.
- Every agent heartbeat can be distinguished from task success; stale or absent heartbeat is visible.
- Claude and Codex skill configuration is validated separately; invalid wildcard skill names are rejected before execution.
- Missing provider credentials, unavailable connectors, failed tests, missing evidence, or missing approvals produce explicit blocked states rather than simulated success.
- Automated tests cover success, invalid input, permission denial, duplicate delivery, lease expiry, handoff loops, stale heartbeat, and approval denial.
- No production deployment, merge, payment, external message, purchase, or publication is performed by this implementation branch.

## Known boundary

A fully general reasoning agent cannot be created from skill files alone. The operating system will provide the execution, routing, memory/evidence, and safety framework. Genuine LLM reasoning requires a configured model runtime; it remains optional and must not silently introduce paid usage. The initial implementation must clearly distinguish deterministic execution from model-assisted execution.

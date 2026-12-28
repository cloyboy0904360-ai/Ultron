# ULTRON Agent Network

**Last reviewed:** 2026-12-28  
**Purpose:** Four bounded worker identities for the five active income streams. ULTRON CORE coordinates routing, approvals and state; it is not a fifth worker.

## Worker identities and scope

| Worker | Responsibilities | Compatibility labels |
|---|---|---|
| REVENUE | Research, qualification and approved revenue-pipeline tasks | `agent:revenue` |
| COMMERCE | Product, sourcing, pricing and approved commerce operations | `agent:commerce` |
| OPERATIONS | Workflow engineering, project management, automation and readiness checks | `agent:ops` |
| FINANCE_CONTROL | Finance controls, governance, security and analytics | `agent:finance`, `agent:guardian` |

**Important routing correction:** `agent:ops` maps to **OPERATIONS**, not COMMERCE. The workflow implementation in `.github/workflows/agent-runtime.yml` is authoritative for runtime routing. This document must not be used to override the code mapping.

## Execution model

- ULTRON CORE coordinates four bounded workers and the five-stream portfolio.
- Issue-triggered work must be owner-authorized, use exactly one valid `agent:*` label, carry a valid `ultron-task` block, use an allowlisted operation, and satisfy the project's readiness requirements.
- One invocation performs one bounded task. Completion requires a result, evidence, and an explicit lifecycle update; a successful workflow run alone is not proof of business completion.
- The workflow defines a 15-minute scheduled poll and a separate six-hour NOVA discovery schedule.
- **Scheduled heartbeat is currently disabled** by `ULTRON_HEARTBEAT_ENABLED=false`. The latest inspected scheduled run (2026-12-28) had all four workers IDLE, zero tasks processed, and NOVA discovery skipped. Continuous autonomous execution is therefore **NOT VERIFIED**.
- The six-hour NOVA schedule is configured, but its successful execution has not been independently verified in the latest observed run.

## Queue and lifecycle contract

1. Confirm the task is in the five-stream active scope.
2. Confirm the issue author and repository are authorized.
3. Confirm exactly one supported worker label and one valid lifecycle state.
4. Validate the task payload against the registered operation schema.
5. Confirm the linked Project status is Ready where required.
6. Check approval gates before any external communication, publishing, contract, payment, spending, subscription, or sensitive disclosure.
7. Execute one bounded step and persist its evidence.
8. Retry only within explicit attempt/time limits; never create an unbounded loop.
9. Require independent verification before marking a business stage complete.
10. Move to the next eligible task only after evidence is recorded.

A task marked READY in prose but missing the required issue label or Project readiness state is **not dispatch-ready**.

## Approval and safety boundaries

- £0-upfront remains the default: no paid subscriptions, credits, purchases, pre-funding or plan upgrades without explicit owner approval.
- Human approval is required for spending, payments, contracts/binding commitments, external outreach, publishing, account connections and sensitive disclosures.
- The worker may prepare drafts, research, test code and produce internal reports within the approved scope.
- No worker may infer permission to publish, contact prospects, submit applications or change account settings from a successful test run.
- Legacy integrations and missions not listed in `ACTIVE_FIVE_STREAM_PORTFOLIO.md` are out of active scope unless explicitly reactivated by the owner.

## Current production truth

The repository contains deterministic handlers and GitHub Actions workflows. It does **not** currently prove a continuously operating production service:
- Scheduled heartbeat is disabled.
- No live LLM provider/model and usage evidence are verified.
- The 7,000-credit provider/measurement remains unresolved.
- The durable execution ledger is still a draft PR and is not connected to the active worker.
- Persistent hosting, end-to-end recovery, monitoring and rollback are not yet verified.
- The Supabase ledger work is proposal-only; no hosted migration has been applied.

Do not describe ULTRON as autonomously operating the five businesses until the runtime, provider, persistence, approvals, monitoring, recovery and independent-verification gates all pass.

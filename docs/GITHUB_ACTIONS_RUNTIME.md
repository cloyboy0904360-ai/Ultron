# ULTRON Four-Agent GitHub Actions Runtime

## Deployment model

ULTRON uses four role-scoped workers: REVENUE, COMMERCE, OPERATIONS and FINANCE_CONTROL. Each worker runs one bounded task and exits. Scheduled/manual runs use a four-job matrix every fifteen minutes; an authorised issue label can trigger one bounded task immediately. This is scheduled/event-driven execution, not a continuously resident 24/7 service.

## Worker matrix

The matrix is defined in `.github/workflows/agent-runtime.yml`; operation ownership is defined in `ultron/agents.py`.

| Agent | Responsibilities |
| --- | --- |
| REVENUE | Opportunity breakdown, sales drafts, SEO briefs, zero-budget growth drafts and customer-response drafts |
| COMMERCE | Product quality, supplier evidence, pricing, listing drafts and fulfilment readiness |
| OPERATIONS | Engineering review, task sequencing and automation readiness |
| FINANCE_CONTROL | Margin calculations, security-control checks and KPI summaries |

## Task submission

Create a GitHub issue authored by a repository owner, collaborator or member. Add `status:ready` and exactly one existing capability label. Existing labels are mapped to one of the four core agents; they do not launch separate legacy workers. Include a human-readable description and one fenced `ultron-task` JSON block containing exactly `operation` and `input`.

Example:

```text
Prepare a search brief for UK pet travel accessories.
```

```ultron-task
{
  "operation": "keyword_brief",
  "input": {
    "seed_topic": "UK pet travel accessories",
    "audience": "UK dog owners"
  }
}
```

Label the issue `agent:seo` (an existing REVENUE capability label). The selected core agent must own the requested operation or the task fails closed.

## Safe invocation defaults

A worker invocation is a non-mutating dry run by default. It reads the eligible queue item and parses its task, then reports the agent, issue and operation without acquiring a lease, changing labels, adding comments, executing a handler, or calling an AI provider. Queue mutation and task execution require the explicit `--execute` flag. A dry run skips stale-lease recovery because recovery changes issue state.

Make heartbeat delivery is disabled unless `ULTRON_HEARTBEAT_ENABLED=true` is explicitly configured. When disabled, the worker records `SKIPPED_DISABLED` and does not make an HTTP request, even if the webhook URL secret is present. The URL remains required and validated only when heartbeat delivery is explicitly enabled.

AI remains independently gated by `ULTRON_AI_ENABLED`; keep it false until a separately approved provider configuration and cost verification.

## Queue lifecycle and evidence

READY -> RUNNING -> VERIFIED. Missing evidence moves a task to BLOCKED; invalid input or an unallowlisted operation moves it to FAILED. Workers record a lease, attempt number, run ID, command metadata, result/failure JSON and timestamps in issue comments. Each core agent has its own concurrency group; retries are bounded. A stale lease may be reclaimed after 30 minutes.

GitHub Issues does not provide a transactional lease primitive. Workers therefore remain restricted to side-effect-free operations.

## Security and approvals

- Workflow permissions are `contents:read` and `issues:write`.
- Only repository owners, collaborators and members can submit eligible tasks.
- Exactly one mapped capability label and `status:ready` are required.
- Credentials and customer secrets must not be placed in issue bodies, logs, docs or source.
- Routine factual business communications are within delegated authority only after an approved channel and compliance checks exist; this worker currently has no live email-sending adapter.
- Customer onboarding, scheduling, delivery and payment follow-up may occur only within exact owner-approved contract terms; this worker currently has no live contract/signature/invoice/payment adapter.
- Contract acceptance/signature, binding variations/termination, legal attestations, guarantees, spending, payments, refunds, credit, subscriptions and settlements require fresh owner approval bound to exact action and payload.
- Unknown actions fail closed. Approval records must be authenticated by a trusted owner-facing control; an agent cannot approve its own request.
- A passing checklist is not a substitute for owner approval, authentication or provider verification.
- The worker calls the deterministic authority policy and stores synthetic approval IDs, payload hashes, workflow states and hash-chained audit events in GitHub Issue comments. Because this repository is public, live restricted actions and all future side-effect handlers are blocked; only synthetic tests on deterministic read-only handlers may use this approval path.

## Verification gate

The four-agent branch must pass `ruff check .`, `pytest -q` and `python scripts/validate_repository.py`. Verify dry-run mode first for each core agent and confirm that issue labels and comments remain unchanged. Only after explicit approval may a separate controlled execution test be considered. Scheduled recurrence, lease recovery under contention, Make heartbeat delivery and live commerce integrations remain separate acceptance gates.

The handlers are deterministic operations, not general-purpose LLM agents. A fifteen-minute schedule is not proof of uninterrupted 24/7 availability. Production remains BLOCKED until every release gate is independently verified.


## Operational owner approvals and public-repository restriction

The worker integrates `ultron.authority` with `ultron.approval_store.GitHubApprovalStore`. A task may include `_authority_action`; the worker hashes the remaining input and stores only the action, approval ID, expiry, requester and payload hash in its approval comment. It never copies the exact payload into the approval comment. The owner identity defaults to `github.repository_owner`; the Actions variable `ULTRON_OWNER_GITHUB_LOGIN` may override it. An owner grant must be a comment on the same Issue with the exact `ULTRON_APPROVAL_GRANTED` marker and approval ID. The worker verifies the authenticated GitHub `user.login`, exact payload hash and expiry, then consumes a successful approval once.

**This repository is public.** The worker blocks live legal/financial commitments and all future side-effect handlers here. Only explicitly marked synthetic tests against deterministic read-only handlers may exercise the approval path. Do not put real customer, contract, legal or payment information in GitHub Issues. A private task queue and private approval interface are required before live contracts or financial commitments can be enabled.

The audit stream is hash-chained and full comment history is paginated before verification. This detects modified or missing interior events, but GitHub comments are not immutable; a deleted final event cannot be detected. Production requires a protected append-only audit sink. The current handlers remain deterministic and side-effect-free; no live email, signature, invoice, payment or banking provider is connected.

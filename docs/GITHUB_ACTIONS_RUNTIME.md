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

## Queue lifecycle, delegation and evidence

READY -> RUNNING -> VERIFIED. Missing or unverified evidence moves a task to BLOCKED; invalid input or an unallowlisted operation moves it to FAILED.

GitHub Issues is the shared durable queue. ULTRON can route a list of structured subtasks to the core agent that owns each registered operation. Each delegated task is created as a child issue with one capability label, `status:ready`, and a parent-issue marker. A bot-authored child is eligible only when it was created by `github-actions[bot]`, contains that marker, and its parent issue belongs to an owner, collaborator or member.

Workers record a unique run ID, lease, attempt, command metadata, result/failure JSON and timestamps. Evidence uses schema version 1, includes whether external actions were performed, and is checked for secrets, direct contact data and size limits before it is posted. Evidence capture does not itself establish independent source verification.

Retries are bounded to three attempts for classified transient model-provider failures. A retry returns the task to READY for the next scheduled run. Permanent errors fail closed. GitHub API retries are limited to idempotent GET/PATCH requests; non-idempotent POST writes are never automatically repeated. Stale leases may be reclaimed after 30 minutes.

Issue-triggered and scheduled workers share the same concurrency group for each core-agent identity. This prevents two capability labels for the same core agent from claiming work concurrently.

GitHub Issues does not provide a transactional lease primitive. Concurrency controls reduce collisions, but the workers remain restricted to bounded, non-financial and non-production actions.

## Security and approvals

- Workflow permissions are `contents:read` and `issues:write`.
- Only repository owners, collaborators and members can submit eligible tasks.
- Exactly one mapped capability label and `status:ready` are required.
- Credentials and customer secrets must not be placed in issue bodies, logs, docs or source.
- No spend, payment, refund, supplier order, customer message, publication or production deployment is permitted by these handlers.
- A passing checklist is not a substitute for human approval or provider verification.

## Verification gate

The four-agent branch must pass `ruff check .`, `pytest -q` and `python scripts/validate_repository.py`. Then each core agent must complete one controlled smoke task and leave structured evidence. Scheduled recurrence, lease recovery under contention, Make heartbeat delivery and live commerce integrations remain separate acceptance gates.

The handlers are deterministic operations, not general-purpose LLM agents. A fifteen-minute schedule is not proof of uninterrupted 24/7 availability. Production remains BLOCKED until every release gate is independently verified.

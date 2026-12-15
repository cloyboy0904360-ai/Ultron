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
Prepare an Etsy search brief for handmade home accessories.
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

## Queue lifecycle and evidence

READY -> RUNNING -> VERIFIED. Missing evidence moves a task to BLOCKED; invalid input or an unallowlisted operation moves it to FAILED. Workers record a lease, attempt number, run ID, command metadata, result/failure JSON and timestamps in issue comments. Each core agent has its own concurrency group; retries are bounded. A stale lease may be reclaimed after 30 minutes.

GitHub Issues does not provide a transactional lease primitive. Workers therefore remain restricted to side-effect-free operations.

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

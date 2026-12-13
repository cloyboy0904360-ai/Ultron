# ULTRON Sixteen-Agent GitHub Actions Runtime (zero-upfront design)

## Deployment model

ULTRON has sixteen role-scoped workers. A new issue task uses one dedicated issue-worker job; scheduled and manual runs use a sixteen-job matrix. Every worker runs one bounded task and exits. This is event-driven/scheduled execution, not a continuously resident 24/7 service.

For a new task, add `status:ready` first, then add exactly one `agent:<name>` label last. The final agent-label event starts one issue-worker job, which passes that role to the worker. Only repository owners, collaborators and members are eligible. Reopened tasks are picked up by the 15-minute scheduled poll or a manual run.

Scheduled and manual runs execute all sixteen matrix workers. This keeps single-task issue events efficient while preserving full queue polling.

The runtime uses the public repository, GitHub Issues as the queue/evidence ledger, the automatically provided `GITHUB_TOKEN`, and Python standard library handlers. It does not require Make, Shopify, eBay, Stripe, supplier or carrier credentials for internal draft/checklist tasks. It does not include paid AI inference.

## Sixteen-worker matrix

The worker matrix is defined in `.github/workflows/agent-runtime.yml` and the operation allowlist in `ultron/agents.py`.

| Agent | Operation | Result type |
| --- | --- | --- |
| NOVA | `break_down_objective` | Bounded execution plan |
| FORGE | `code_review_checklist` | Code/security review checklist |
| SALES | `draft_reply` | Unsent sales reply |
| SEO | `keyword_brief` | Search research brief; no fabricated metrics |
| OPS | `fulfilment_readiness` | BLOCKED unless all fulfilment evidence flags are true |
| FINANCE | `calculate_margin` | GBP calculation using integer pence |
| PIXEL | `draft_product_listing` | Unpublished listing draft |
| GUARDIAN | `security_gate` | Missing security controls; no production approval |
| PM | `prioritise_tasks` | Input-order task sequence |
| PRODUCT | `product_quality_check` | Product evidence completeness |
| SOURCING | `supplier_evidence_check` | Supplier evidence completeness |
| PRICING | `calculate_unit_economics` | Contribution from integer pence inputs |
| CUSTOMER | `draft_customer_response` | Unsent customer response |
| GROWTH | `draft_growth_experiment` | Zero-budget experiment draft |
| ANALYTICS | `summarise_kpis` | KPI calculation from supplied values |
| AUTOMATION | `workflow_readiness_check` | Workflow control checklist; no activation |

Each role has exactly one allowlisted operation in this first expansion. New operations must remain bounded, tested and side-effect-free until a separate approval-gated integration design is reviewed.

## Task submission

Create a GitHub issue authored by a repository owner, collaborator or member. Add `status:ready` first. Add exactly one `agent:<name>` label as the final label change to trigger that agent. Include a human-readable description and one fenced `ultron-task` JSON block.

Example for SEO:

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

The agent label selects the worker. The operation allowlist selects the handler. Slash commands are parsed as request metadata; they do not change permissions or execute arbitrary instructions.

## Queue lifecycle and evidence

READY -> RUNNING -> VERIFIED. Missing evidence moves a task to BLOCKED; exceptions move it to FAILED. Workers record a lease, attempt number, run ID, command metadata, result/failure JSON and timestamps in issue comments. Each agent has a concurrency group; retries are bounded. A stale lease may be reclaimed after 30 minutes.

GitHub Issues does not provide a transactional lease primitive. The first runtime therefore remains restricted to side-effect-free operations. No external payment, order, message, shipment or irreversible action is permitted.

## Security and approvals

- Workflow permissions are `contents:read` and `issues:write`.
- Only repository owners, collaborators and members can submit eligible tasks.
- Exactly one agent label and `status:ready` are required.
- Credentials and customer secrets must not be placed in issue bodies, logs, docs or source.
- No spend, payment, refund, supplier order, customer message, publication or production deployment is permitted by these handlers.
- A passing checklist is not a substitute for human approval or a provider's own verification.

## Verified runtime evidence

The sixteen-role expansion is merged to main. All sixteen jobs completed in full-matrix workflow run #49123383359. Issues #59–#74 contain the task leases and structured result comments. Eleven role tasks were marked VERIFIED; five were correctly marked BLOCKED by intentionally missing evidence flags. No task failed. CI passed dependency installation, lint, tests and repository policy validation.

The handlers are deterministic operations, not general-purpose LLM agents. A 15-minute scheduled trigger is not proof of uninterrupted 24/7 availability. The manual full-matrix smoke run is not proof that scheduled recurrence, stale-lease recovery under contention, or monitoring/alerting is working. Payment/fulfilment adapters, AI provider, authoritative inventory and end-to-end commerce tests remain separate gates. Production remains BLOCKED.

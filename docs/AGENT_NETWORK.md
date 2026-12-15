# ULTRON Four-Agent Operating Network

ULTRON CORE coordinates four active worker identities. The sixteen existing capabilities are retained as operations inside these four agents; legacy worker identities are no longer accepted by the runtime.

## Core agents and capability ownership

| Core agent | Retained capabilities | Operations |
| --- | --- | --- |
| REVENUE | NOVA, SALES, SEO, GROWTH, CUSTOMER | `break_down_objective`, `draft_reply`, `keyword_brief`, `draft_growth_experiment`, `draft_customer_response` |
| COMMERCE | PRODUCT, SOURCING, PRICING, PIXEL, OPS | `draft_product_listing`, `product_quality_check`, `supplier_evidence_check`, `calculate_unit_economics`, `fulfilment_readiness` |
| OPERATIONS | FORGE, PM, AUTOMATION | `code_review_checklist`, `prioritise_tasks`, `workflow_readiness_check` |
| FINANCE_CONTROL | FINANCE, GUARDIAN, ANALYTICS | `calculate_margin`, `security_gate`, `summarise_kpis` |

ULTRON CORE is the orchestrator, approval gate and shared status authority. It is not a fifth worker.

## Queue and runtime

- Queue: GitHub Issues in this repository.
- Each task uses exactly one existing capability label. The runtime maps `agent:nova`, `agent:sales`, `agent:seo`, `agent:growth`, and `agent:customer` to REVENUE; `agent:product`, `agent:sourcing`, `agent:pricing`, `agent:pixel`, and `agent:ops` to COMMERCE; `agent:forge`, `agent:pm`, and `agent:automation` to OPERATIONS; and `agent:finance`, `agent:guardian`, and `agent:analytics` to FINANCE_CONTROL. These labels are compatibility selectors, not separate worker identities.
- Each task also has exactly one lifecycle label: `status:ready`, `status:running`, `status:verified`, `status:blocked`, `status:awaiting-approval`, `status:failed`, or `status:paused`.
- The fenced `ultron-task` JSON block is the executable contract; free text is context only.
- Issue-triggered runs map the existing capability label to one of four core agents and process one bounded task. Scheduled/manual runs poll the mapped legacy labels once per core agent every fifteen minutes or on manual dispatch.
- Every worker acquires one bounded task, records a lease/attempt and writes versioned structured evidence.
- ULTRON can split a trusted parent task into child issues and route each child to the core agent that owns its operation.
- A bot-created child task is accepted only when it was created by `github-actions[bot]`, contains a parent marker, and its parent was authored by a trusted repository member.
- Issue-triggered and scheduled workers share one concurrency group per core agent.
- The four core agent allowlists in `ultron/agents.py` plus `ultron/permissions.py` are the execution authority. `ultron/tool_executor.py` enforces both checks before every registered deterministic operation runs.

## Tool permissions and safety boundaries

- Research, read-only inspection, drafting, calculations, evidence capture, task routing and tests are permitted when they are in the selected agent's scope.
- Sending messages, publishing, purchases, spending, refunds, transfers, account changes, registrations, acceptance of terms, merges, external commitments and production deployment require an approval scoped to that exact action.
- Credential extraction, impersonation, bypassing controls and destructive deletion are always denied.
- REVENUE drafts only; it cannot send messages, publish campaigns or claim sales.
- COMMERCE checks product, supplier and fulfilment evidence; it cannot publish listings, place supplier orders or dispatch goods.
- OPERATIONS prepares technical and workflow checks; it cannot merge or deploy.
- FINANCE_CONTROL calculates and checks controls; it cannot spend, transfer, refund or grant production approval.
- No task can send customer messages, publish listings, spend money, process live payments, place orders or dispatch goods.

## Free-model policy

The optional OpenRouter adapter is disabled unless `ULTRON_AI_ENABLED=true`. It requires an API key and an explicit model allowlist. Before inference, it checks the provider catalogue and requires both prompt and completion prices to be zero. It has no paid-model fallback. Model output is analysis/drafting only, is marked NOT_VERIFIED, and cannot invoke tools or external actions. No account credentials or paid service have been configured or verified by this branch.

## Runtime truth

The autonomous execution changes are on a separate feature branch and are not production-live. CI verifies the repository code and tests; it does not prove four real agent smoke tasks, scheduled recurrence, external provider access, Make heartbeat delivery or live commerce integration. Those remain separate release gates.

The runtime is four scheduled/event-driven workers, not six independent always-on agents. Shopify Scottish Pride is excluded; Tiny Harbour, eBay and the approved Stripe account remain separate integrations requiring read-only verification and explicit approval before any commerce action.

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
- Every worker acquires one task, records a lease/attempt and writes structured evidence.
- Only trusted repository members' issues are eligible.
- The four core agent allowlists in `ultron/agents.py` are the execution authority.

## Safety boundaries

- REVENUE drafts only; it cannot send messages, publish campaigns or claim sales.
- COMMERCE checks product, supplier and fulfilment evidence; it cannot publish listings, place supplier orders or dispatch goods.
- OPERATIONS prepares technical and workflow checks; it cannot merge or deploy.
- FINANCE_CONTROL calculates and checks controls; it cannot spend, transfer, refund or grant production approval.
- No task can send customer messages, publish listings, spend money, process live payments, place orders or dispatch goods.

## Runtime truth

The four-agent runtime is being introduced on a separate feature branch. It is not production-live until CI, four-agent smoke tests, scheduled recurrence, queue/lease recovery and Make heartbeat delivery have been independently verified.

The handlers remain deterministic Python operations, not independent LLM-powered agents. No paid inference provider is assumed. Shopify Scottish Pride is excluded; Tiny Harbour, eBay and the approved Stripe account remain separate integrations requiring read-only verification and explicit approval before any commerce action.

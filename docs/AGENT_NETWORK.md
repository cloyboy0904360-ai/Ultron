# ULTRON Four-Agent Operating Network

**Shared operating authority:** Every role in this network inherits the canonical [ULTRON Core Operating Protocol](GLOBAL_AGENT_OPERATING_STANDARD.md) v1.1.0 through the root `AGENTS.md`, shared worker loader and LLM system-prompt loader. This applies to REVENUE, COMMERCE, OPERATIONS, FINANCE_CONTROL and future roles; no role or workflow may create a weaker local policy.

ULTRON CORE coordinates four active worker identities. The sixteen existing capabilities are retained as operations inside these four agents; legacy worker identities are no longer accepted by the runtime.

## Core agents and capability ownership

| Core agent | Retained capabilities | Operations |
| --- | --- | --- |
| REVENUE | NOVA, SALES, SEO, GROWTH, CUSTOMER | `break_down_objective`, `draft_reply`, `keyword_brief`, `draft_growth_experiment`, `draft_customer_response`, `screen_employment_opportunity` (NOVA only) |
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
- The four core agent allowlists in `ultron/agents.py` are the execution authority. NOVA's `screen_employment_opportunity` operation validates one public opportunity record, applies deterministic checks and returns a minimal evidence summary; it does not fetch sources, submit applications or contact employers.\n- The NOVA discovery scheduler runs every six hours from public UK sources, creates at most five deduplicated issue tasks per run, and then invokes the same `agent:nova` screening route. Its initial adapter is the GOV.UK Find a job public search; only explicit remote listings are queued. Source facts remain `PARTIAL` until independently confirmed.
- Employment work enters the same queue through exactly `agent:nova` plus one lifecycle label. The worker changes the lifecycle label and writes a structured `ULTRON_RESULT` comment; that issue is the operational dashboard record. The lifecycle label describes task processing, while `screening_status` separately describes the opportunity outcome.

## Delegated business authority and approval boundaries

- REVENUE may research and qualify prospects, prepare proposals/contracts, and send routine factual business communications within approved business scope and compliant channels.
- Agents may onboard customers, schedule and deliver work within exact owner-approved contract terms, prepare invoices, send payment reminders, maintain records and quality-check delivery.
- Owner approval is mandatory before contract acceptance/signature, binding term variations or termination, legal attestations, guarantees, spending, payments, refunds, credit, subscriptions, settlements or other financial commitments.
- Approval must be explicit, owner-issued, time-limited and bound to the exact action and exact terms/amount/counterparty. Changed terms require fresh approval.
- Agents may draft legal documents but do not provide legal advice or independently decide legal enforceability.
- COMMERCE, OPERATIONS and FINANCE_CONTROL retain their separate role allowlists; no role may bypass the approval policy.
- Credential disclosure, impersonation, disabling security controls and audit deletion/rewriting remain prohibited.
- These permissions describe policy authority; live email, signature, invoicing and payment adapters remain disabled until separately implemented and verified.

## Runtime truth

The four-agent runtime is being introduced on a separate feature branch. It is not production-live until CI, four-agent smoke tests, scheduled recurrence, queue/lease recovery and Make heartbeat delivery have been independently verified.

The handlers remain deterministic Python operations, not independent LLM-powered agents. No paid inference provider is assumed. Shopify Scottish Pride is excluded; Tiny Harbour, eBay and the approved Stripe account remain separate integrations requiring read-only verification and explicit approval before any commerce action.

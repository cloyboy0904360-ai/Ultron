# ULTRON Sixteen-Agent Operating Network

ULTRON has a target network of sixteen role-scoped workers. ULTRON CORE is the control plane for policy, scheduling, authentication and audit; it is not counted as a seventeenth worker.

## Agent roster and operation boundary

| Agent | Responsibility | Allowlisted operation | Authority boundary |
| --- | --- | --- | --- |
| NOVA | Commercial intelligence and opportunity breakdown | `break_down_objective` | Plans and ranks; cannot approve spend or override policy |
| FORGE | Engineering, code review and integration safety | `code_review_checklist` | Prepares reviews; cannot deploy or merge |
| SALES | Lead qualification and revenue conversion | `draft_reply` | Draft only; cannot send or claim a sale |
| SEO | Organic discovery and search research | `keyword_brief` | Research brief only; no ranking or volume claims |
| OPS | Orders, supplier and fulfilment readiness | `fulfilment_readiness` | Fail-closed; never dispatches or orders stock |
| FINANCE | Margin calculation and financial controls | `calculate_margin` | Calculates from supplied values; no transfers, refunds or spending |
| PIXEL | Creative and listing presentation | `draft_product_listing` | Draft only; cannot publish |
| GUARDIAN | Security, privacy and compliance control checks | `security_gate` | Reports missing controls; cannot grant production approval |
| PM | Task sequencing and dependency coordination | `prioritise_tasks` | Preserves submitted order; does not invent priority scores |
| PRODUCT | Product specification and evidence quality | `product_quality_check` | Blocks incomplete product evidence; cannot list |
| SOURCING | Supplier identity, stock, reseller and terms checks | `supplier_evidence_check` | Blocks missing evidence; cannot place supplier orders |
| PRICING | Unit economics and contribution | `calculate_unit_economics` | Calculates supplied pence values; cannot change prices |
| CUSTOMER | Customer service and complaint handling | `draft_customer_response` | Draft only; cannot send, refund or credit |
| GROWTH | Acquisition and retention experiments | `draft_growth_experiment` | Zero-budget draft only; cannot launch paid promotion |
| ANALYTICS | KPI and conversion summaries | `summarise_kpis` | Calculates supplied data; does not claim source reconciliation |
| AUTOMATION | Workflow readiness and operational controls | `workflow_readiness_check` | Readiness checklist only; cannot activate integrations |

## Runtime and queue protocol

- Queue source: GitHub Issues in this repository.
- Assignment: exactly one `agent:<name>` label and one `status:ready` label.
- Status labels: `status:ready`, `status:running`, `status:verified`, `status:blocked`, `status:awaiting-approval`, `status:failed`, `status:paused`.
- The `ultron-task` fenced JSON block is the executable contract; free text is context only.
- Each worker claims one bounded task, records a lease/attempt and persists structured evidence.
- Only trusted repository members' issues are eligible.
- Role allowlists in `ultron/agents.py` are the execution authority; issue labels select the worker.
- No task may send customer messages, publish listings, spend money, process live payments, place orders or dispatch goods.

## Verified implementation status

**Sixteen-role runtime:** merged to `main`. All sixteen worker jobs completed one controlled full-matrix smoke run (GitHub Actions run #49123383359). All sixteen produced structured issue evidence. Eleven tasks were marked VERIFIED: NOVA, FORGE, SALES, SEO, FINANCE, PIXEL, PM, PRICING, CUSTOMER, GROWTH and ANALYTICS. Five correctly returned BLOCKED because required evidence flags were deliberately false: OPS, GUARDIAN, PRODUCT, SOURCING and AUTOMATION. No task was marked FAILED.

**What this proves:** all sixteen deterministic role handlers can be invoked by the GitHub Actions runtime, acquire a task, and record a structured result. The role-specific allowlists and draft/fail-closed boundaries were exercised.

**What this does not prove:** sixteen independent LLM-powered agents, always-on 24/7 operation, scheduled recurrence, lease recovery under contention, monitoring/alerting, or live Shopify/eBay/Stripe/supplier/carrier integrations. The handlers are deterministic and side-effect-free, not general-purpose AI agents.

## Production boundaries

- OPS remains BLOCKED without independently verified payment, supplier stock, delivery method and customer address.
- GUARDIAN checks controls but cannot approve production release.
- PRODUCT and SOURCING remain blocked until real product/supplier evidence is supplied.
- Payment and fulfilment adapters, authoritative inventory, AI provider, monitoring and account-level security settings remain separate release gates.
- No simulated payment, dispatch, sale or delivery is real-world evidence.
- Production stays BLOCKED until all mandatory gates in `docs/CORE_RELEASE_GATE.md` are independently passed and the user approves the specific release.

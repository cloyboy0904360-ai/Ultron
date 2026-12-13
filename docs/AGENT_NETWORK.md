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

## Shared handover ledger

The shared ledger is GitHub issue #76: https://github.com/cloyboy0904360-ai/Ultron/issues/76. The repository is public, so the ledger stores only non-sensitive operational metadata and source-issue references. Never place customer names, contact details, addresses, payment data, private messages, credentials or tokens in it.

Each worker reads the latest five versioned handover records before executing its deterministic operation, then appends a handover containing only source issue number, role, operation, result status and run ID. The latest 100 comments are fetched newest-first; each worker reads the newest five trusted records. The records are available in the worker's evidence for audit and future AI-provider context. The current deterministic handlers do not perform LLM reasoning or autonomously learn from the context.

## Implementation status

**Main branch baseline:** six workers were merged in PR #27. Smoke issues #28–#33 recorded five completed deterministic handlers and one expected OPS BLOCKED result with no dispatch.

**Sixteen-role and controller feature branch:** `feature/ultron-continuous-controller` contains the sixteen deterministic role handlers, bounded central controller, versioned shared handover store, worker read/write integration, and a single serialized GitHub Actions controller workflow configured for best-effort five-minute cycles. The legacy `--agent` entry point remains supported.

**CI evidence:** GitHub Actions run 49132002163 passed Ruff lint, the full pytest suite (91 tests) and repository policy validation. This verifies code and workflow policy tests, not a live scheduled cycle.

**Make heartbeat:** an existing active Make webhook receiver and Data Store were found. The encrypted GitHub Actions secret `ULTRON_HEARTBEAT_URL` is configured and its name verified. To protect the Make Free allowance (1,000 operations/month), the controller deduplicates heartbeats through issue #76 and sends at most once every six hours (approximately 360 module operations/month for the three-module scenario). The scenario still has zero executions and zero records until the first real controller run.

**Activation status:** the workflow is on a feature branch. GitHub scheduled workflows run from the default branch, so the five-minute schedule is **NOT ACTIVE** until the change is reviewed and merged to the default branch. A real scheduled/event-triggered run, Make heartbeat, contention test and operational monitoring check are still required.

The handlers remain deterministic and side-effect-free, not LLM-powered agents. GitHub Actions is best-effort scheduled execution, not a guaranteed continuously resident 24/7 service.

## Production boundaries

- OPS remains BLOCKED without independently verified payment, supplier stock, delivery method and customer address.
- GUARDIAN checks controls but cannot approve production release.
- Payment and fulfilment adapters, authoritative inventory, AI provider, monitoring and account-level security settings remain separate release gates.
- No simulated payment, dispatch, sale or delivery is real-world evidence.
- Production stays BLOCKED until all mandatory gates in `docs/CORE_RELEASE_GATE.md` are independently passed and the user approves the specific release.

# AIRWISE UK — ULTRON Master Task Register

## Mandatory status system

- `READY`
- `RUNNING`
- `VERIFIED`
- `BLOCKED`
- `AWAITING APPROVAL`
- `FAILED`
- `PAUSED`
- `NOT VERIFIED`

## Completion gates

Every task follows:

`CORRECT -> COMPLETE -> CONNECTED -> WORKING -> LIVE -> MEASURED -> EVIDENCE CAPTURED`

A code change passing CI is technical verification, not proof of a live business process or revenue.

## Unified four-agent queue

| Task | Agent / owner | Status | Evidence target |
| --- | --- | --- | --- |
| Coordinate priorities, dependencies and opportunity selection | ULTRON CORE | RUNNING | One ordered queue with source-linked run evidence |
| Research market demand and discover opportunities | REVENUE | RUNNING | Dated primary sources, eligibility, buyer/problem evidence and rejection reasons |
| Qualify customers and prepare acquisition offers | REVENUE | READY | Source-linked prospect record, qualification rationale and owner-reviewed draft |
| Maintain the Shark affiliate campaign across approved channels | REVENUE + COMMERCE | RUNNING | Correct product link, current platform terms, content evidence, clicks and verified commission |
| Verify product, affiliate, price and fulfilment evidence | COMMERCE | READY | Product identity, commission terms, stock/fulfilment where relevant and contribution calculation |
| Maintain runtime, integrations, tests and workflow readiness | OPERATIONS | RUNNING | Passing CI, four-agent smoke test, queue recovery and integration health evidence |
| Reconcile costs, fees, refunds and settled receipts | FINANCE_CONTROL | READY | Provider-referenced settlement and reconciled ledger |
| Build and verify GTM lifecycle and reporting | OPERATIONS + REVENUE | RUNNING | PR #129 CI/security checks, tested lifecycle, persistence/reporting and task integration |

## Capability consolidation

- REVENUE owns opportunity intelligence, customer discovery, sales drafts, SEO, growth and customer communication drafts.
- COMMERCE owns product, affiliate, sourcing, pricing, listing and fulfilment checks.
- OPERATIONS owns engineering, task coordination, GitHub Skills, automation and failure recovery.
- FINANCE_CONTROL owns financial calculations, security checks, KPI summaries and settlement evidence.

The former sixteen names are capability labels only; they are not independent worker identities.

## Current evidence and blockers

- The four-agent deterministic handlers exist. Their current end-to-end runtime, scheduled recurrence, queue lease recovery and independent smoke results still require verification.
- Market Intelligence and Revenue Opportunity Lab code and scheduled workflow definitions exist; latest successful scheduled executions and artifacts must be checked before calling them live.
- PR #129 introduces the source-traceable GTM lifecycle model and operating documentation. It is not merged or deployed.
- PR #128 contains the free-model/runtime-gate changes and remains a separate review. AI and external delivery remain disabled by default.
- Composio integration configuration and connected actions are NOT VERIFIED.
- No customer contact, publication, paid service activation, account write, production deployment or settled new revenue is claimed by this register.
- No Shopify, Scottish Pride, Tiny Harbour or unrelated legacy commerce mission is in the active AIRWISE UK scope.

## Safety

No worker may send customer messages, publish content, register or accept terms, spend money, process live payments, place supplier orders, issue refunds, change connected accounts, merge or deploy without the specific required approval. Keep research and draft preparation separate from external execution.

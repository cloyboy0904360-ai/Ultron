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

## Active five-stream mission queue

The five active workstreams for the current operating phase are defined in [ACTIVE_FIVE_STREAM_PORTFOLIO.md](ACTIVE_FIVE_STREAM_PORTFOLIO.md). This portfolio overlay supersedes the earlier six opportunity lanes as the current execution focus; the legacy JSON schema remains unchanged until a separately tested migration.

| Workstream | Primary role | Status | Immediate internal task | External-action boundary |
| --- | --- | --- | --- | --- |
| AIRWISE UK — Shark NeverChange5 affiliate | PIXEL / SEO | NOT VERIFIED | Verify product link, current commission/attribution and settlement evidence; use only brand-confirmed channels. | No publishing through mismatched Buffer/Metricool accounts. |
| Trucks AI — UK trucking AI explainers | PIXEL / SEO | NOT VERIFIED | Verify channel identity, upload permission, source accuracy, media rights and first documentary readiness. | No upload until channel permission and content checks are verified. |
| AIRWISE Agency — SME digital visibility and AI services | NOVA | NOT STARTED | Prepare one demonstration audit and evidence-backed UK SME prospect shortlist. | No prospect contact or customer-specific proposal without approval. |
| BuilderFlow AI — construction-business workflows | NOVA | NOT STARTED | Prepare one working construction workflow demonstration and bounded service scope. | No client contact, contract or production deployment without approval. |
| Remote online employment | NOVA | NOT STARTED | Research suitable roles and prepare factual, tailored application materials. | No application submission, legal attestation or identity action without approval. |

These are five separate workstreams, not five verified revenue sources. Status changes require source-linked evidence. Do not count views, clicks, pending commissions, proposals or applications as received income.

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
- Routine compliant publishing is authorised on the approved AIRWISE UK channels, subject to channel-specific checks and affiliate disclosure. The finance control module enforces 50% reinvestment / 50% retained allocation on cleared receipts, blocks overspending and writes audit records. Actual publication, spend execution, ledger runtime integration and settled new revenue are NOT VERIFIED until operational tests and connected adapters prove them.
- No Shopify, Scottish Pride, Tiny Harbour or unrelated legacy commerce mission is in the active AIRWISE UK scope.

## Safety

No worker may send customer messages, register or accept terms, borrow, use personal funds, create recurring commitments, process live payments, place supplier orders, issue refunds, change connected accounts, merge or deploy without the specific required approval. Routine compliant publishing on the approved AIRWISE UK channels is pre-authorised; one-off spend is permitted only from the evidenced cleared 50% reinvestment balance. Keep authorisation distinct from actual execution.

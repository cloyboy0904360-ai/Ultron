# ULTRON Master Control Dashboard

## Current operating model

ULTRON CORE coordinates four core workers. Former sixteen capabilities are grouped into four allowlists; the legacy identities are no longer scheduled.

| Agent | Scope | Runtime status |
| --- | --- | --- |
| REVENUE | Opportunities, sales drafts, SEO, growth and customer drafts | NOT VERIFIED — four-agent branch pending CI and smoke test |
| COMMERCE | Product, supplier, pricing, listing and fulfilment checks | NOT VERIFIED — four-agent branch pending CI and smoke test |
| OPERATIONS | Engineering, task coordination and automation readiness | NOT VERIFIED — four-agent branch pending CI and smoke test |
| FINANCE_CONTROL | Finance calculations, security checks and KPI summaries | NOT VERIFIED — four-agent branch pending CI and smoke test |

## Platform and business status

| Area | Status | Evidence / next action |
| --- | --- | --- |
| GitHub runtime | DEVELOPMENT — PR #142 draft, not merged | CI passed on the implementation head; verify the latest documentation-only commit and complete four-agent smoke tasks before release |
| Shared LLM adapter | IMPLEMENTED IN PR #142 — CI VERIFIED; NOT MERGED | OpenRouter zero-price path preserved; Free-LLM Router path and no-card provider allowlist added; live router connection and smoke test NOT VERIFIED |
| Make heartbeat | BLOCKED / NOT VERIFIED | Existing scenario active, but zero executions and zero Data Store records; verify webhook mapping and actual check-ins |
| Tiny Harbour Shopify | ACCESS / CONNECTION NOT VERIFIED | Verify approved store connection read-only; no product changes |
| eBay | ACCESS / CONNECTION NOT VERIFIED | Verify account connection read-only; no listing changes |
| Stripe | AWAITING ACCOUNT CONFIRMATION | Existing connected profile has Scottish Pride identity; do not attach it to Tiny Harbour without confirmation |
| Scottish Pride Shopify | EXCLUDED | Must remain outside ULTRON commerce scope |
| Suppliers and fulfilment | BLOCKED | Require verified supplier identity, stock, reseller terms and delivery evidence |
| Security workflow | BLOCKED | Prior Security Actions run reported startup_failure; investigate separately |
| Revenue | NOT VERIFIED | No first customer payment and completed delivery evidenced in this operating cycle |

## Operating sequence

1. Pass CI and run one controlled task through each of the four agents.
2. Verify scheduled recurrence, queue recovery and evidence capture.
3. Verify Make heartbeat end-to-end; do not infer connectivity from an active scenario.
4. Verify approved Tiny Harbour and eBay connections in read-only mode.
5. Confirm the intended Stripe account before any store association.
6. Select one zero-upfront revenue opportunity and proceed only through explicit approval gates.

## Production decision

**BLOCKED — NOT LIVE.** The four-agent implementation is not yet accepted. Deterministic handlers are not independent LLM agents or continuous 24/7 processes. Live payment, inventory, customer communications and fulfilment remain disabled until independently verified and explicitly approved.

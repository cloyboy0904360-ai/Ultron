# ULTRON Master Task Register

## Mandatory status system

- `READY`
- `RUNNING`
- `VERIFIED`
- `BLOCKED`
- `AWAITING APPROVAL`
- `FAILED`
- `PAUSED`

## Completion gates

Every task follows:

`CORRECT -> COMPLETE -> CONNECTED -> WORKING -> LIVE -> MEASURED -> EVIDENCE CAPTURED`

## Four-agent operational queue

| Task | Agent / owner | Status | Evidence target |
| --- | --- | --- | --- |
| Coordinate priorities, dependencies and opportunity selection | ULTRON CORE | RUNNING | One ordered task queue with source-linked run evidence |
| Acquire and convert one revenue opportunity | REVENUE | BLOCKED | Qualified prospect, approved draft, customer consent and verified settled payment |
| Verify product, supplier, price and fulfilment readiness | COMMERCE | BLOCKED | Live stock, reseller permission, contribution calculation and verified delivery terms |
| Maintain runtime, integrations, tests and workflow readiness | OPERATIONS | RUNNING | Passing CI, four-agent smoke test, queue recovery and integration health evidence |
| Reconcile money and enforce safety controls | FINANCE_CONTROL | BLOCKED | Correct approved Stripe account, provider-referenced settlement and reconciled ledger |

## Capability consolidation

- REVENUE owns NOVA, SALES, SEO, GROWTH and CUSTOMER capabilities.
- COMMERCE owns PRODUCT, SOURCING, PRICING, PIXEL and OPS capabilities.
- OPERATIONS owns FORGE, PM and AUTOMATION capabilities.
- FINANCE_CONTROL owns FINANCE, GUARDIAN and ANALYTICS capabilities.

The former sixteen names are capability labels only; they are not active worker identities.

## Current evidence and blockers

- The former sixteen deterministic handlers completed a controlled matrix smoke run. That historical evidence does not prove the new four-agent runtime.
- The four-agent implementation is on a feature branch and must pass fresh CI and four-agent smoke tests.
- Make heartbeat scenario exists but has zero recorded executions; connectivity is NOT VERIFIED.
- Security Actions previously reported startup_failure; this remains an independent blocker.
- No live payment-to-delivery pathway is production-verified.
- Shopify Scottish Pride remains excluded. Tiny Harbour, eBay and the intended Stripe account require separate authorised connection and read-only checks.

## Safety

No worker may send customer messages, publish listings, spend money, process live payments, place supplier orders, issue refunds or dispatch goods. Production remains BLOCKED until all release gates pass and the user approves the specific release.

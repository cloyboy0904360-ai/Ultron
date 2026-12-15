# ULTRON Core Production Release Gate

## Release decision

**Current decision: BLOCKED — DO NOT DEPLOY TO PRODUCTION.**

ULTRON is being consolidated into four role-scoped workers coordinated by ULTRON CORE. The four-agent branch must be tested independently; historical sixteen-worker smoke results do not qualify as four-agent acceptance evidence.

## Mandatory release gates

| Gate | Required evidence | Current status |
| --- | --- | --- |
| Core controller | Secure task lifecycle, configuration validation, crash recovery and health checks | BLOCKED — orchestration is currently GitHub Issues + Actions, not an always-on controller |
| Four core agents | Four identities, capability allowlists, leases, retries, tests and audit records | PARTIAL — branch CI passes; four live smoke tasks, scheduled recurrence and queue contention remain unverified |
| AI execution adapters | Approved provider, credentials in secret storage, rate limits and failure handling | PARTIAL — opt-in free-only OpenRouter analysis adapter and bounded transient retries exist; credentials/provider access and live inference are not verified; no tool execution |
| Payment | Provider adapter, signed webhook verification, idempotency, amount/currency/order matching and settlement reconciliation | BLOCKED — no live payment adapter verified for Tiny Harbour |
| Fulfilment | Supplier/carrier adapter, verified dispatch response and delivery confirmation | BLOCKED — no live provider adapter |
| Inventory | Authoritative supplier stock, price and availability checks; reservation and rollback | BLOCKED — no live supplier feed |
| Customer acquisition | Approved channel, compliant consent and message controls | BLOCKED — no live customer channel |
| Security | Secret storage, least privilege, branch protection, dependency/secret scanning and incident response | PARTIAL — repository baseline exists; Security Actions workflow startup_failure requires repair |
| Operations | Monitoring, alerting, backups, restore test, log retention and rollback | BLOCKED — not production-proven |
| Financial controls | No-spend default, explicit approvals, reconciled ledger and evidence capture | PARTIAL — fail-closed tool permissions, action-scoped approvals and privacy-checked evidence are tested; live reconciled ledger absent |
| Make heartbeat | Actual four-agent webhook delivery and corresponding Data Store records | BLOCKED — existing scenario has zero executions and zero records |

## Safety constraints

- No customer message may be sent by an agent.
- No listing may be published by an agent.
- No spend, transfer, refund, supplier order or purchase is permitted.
- No production dispatch or fulfilment action is permitted.
- No account association or account-setting change without explicit approval.
- No payment, sale, dispatch or delivery is VERIFIED from a mock or local test.
- Scottish Pride Shopify is excluded; only approved Tiny Harbour/eBay scope may be evaluated.

## Four-agent acceptance test

Before calling the network operational, prove each core agent independently:
1. Acquires only a task bearing its own core-agent label.
2. Rejects legacy worker identities and operations outside its allowlist.
3. Records a unique run ID, lease, attempt and structured result.
4. Recovers an expired lease without repeating side effects.
5. Enforces its role-specific authority boundary.
6. Stops safely on missing inputs, credentials, provider errors or policy violations.
7. Passes unit, integration, concurrency and recovery tests.
8. Runs through the actual scheduled/event-triggered workflow.

## Deployment sequence

1. Pass CI and four-agent unit/worker tests.
2. Run one controlled smoke task through each core agent.
3. Verify scheduled recurrence, stale-lease recovery and concurrency.
4. Repair and verify Security Actions; confirm branch protection and secret handling.
5. Verify Make heartbeat delivery and stored records.
6. Verify Tiny Harbour and eBay connections in read-only mode; confirm the correct Stripe business account separately.
7. Configure any required test-mode payment/fulfilment adapters only after explicit approval.
8. Complete staging end-to-end testing with no real customer impact.
9. Obtain explicit approval for the specific production account, scope and release.
10. Deploy with monitoring, rollback and evidence capture enabled.

## Operating rule

`CORRECT -> COMPLETE -> CONNECTED -> WORKING -> LIVE -> MEASURED -> EVIDENCE CAPTURED`

Any missing gate remains BLOCKED. Do not label ULTRON or its agents LIVE based on documentation, mocks, issue labels or successful unit tests alone.

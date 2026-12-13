# ULTRON Core Production Release Gate

## Release decision

**Current decision: BLOCKED — DO NOT DEPLOY TO PRODUCTION.**

The sixteen-role worker runtime is merged and has completed one controlled full-matrix smoke run. The repository remains a tested automation foundation, not a live commerce operating system.

## Mandatory release gates

| Gate | Required evidence | Current status |
| --- | --- | --- |
| Core controller | Secure runtime, validated configuration, task lifecycle, crash recovery and health checks | BLOCKED — full always-on controller not implemented |
| Sixteen role workers | Separate queues, worker identities, permissions, leases, retries, tests and audit records | PARTIAL — all 16 deterministic handlers executed once; 11 completed and 5 correctly blocked; scheduled recurrence, contention and full recovery acceptance remain unverified |
| AI execution adapters | Approved provider, credentials in secret storage, rate limits and failure handling | BLOCKED — no AI provider connected; current handlers are deterministic |
| Payment | Provider adapter, signed webhook verification, idempotency, amount/currency/order matching and settlement reconciliation | BLOCKED — no live provider adapter |
| Fulfilment | Supplier/carrier adapter, verified dispatch response and delivery confirmation | BLOCKED — no live provider adapter |
| Inventory | Authoritative supplier stock, price and availability checks; reservation and rollback | BLOCKED — no live supplier feed |
| Customer acquisition | Approved channel, compliant consent and message controls | BLOCKED — no live customer channel |
| Security | Secret storage, least privilege, branch protection, dependency/secret scanning and incident response | PARTIAL — repository baseline exists; the Security Actions workflow returned startup_failure on recent PR checks and account-level settings need verification |
| Operations | Monitoring, alerting, backups, restore test, log retention and rollback | BLOCKED — not production-proven |
| Financial controls | No-spend default, explicit approvals, reconciled ledger and evidence capture | PARTIAL — policy documented; live ledger integration absent |

## Known code safety constraints

- Predictable test payment tokens are permitted only outside production.
- Production dispatch is blocked unless a real carrier adapter is explicitly supplied.
- Locally generated test tracking identifiers are not evidence of real shipment.
- A configured adapter still needs a real provider integration test; a callback alone is not proof of carrier acceptance.
- No payment, dispatch, sale or delivery is VERIFIED from a local test.

## Sixteen-agent acceptance test

Before calling the network fully operational, prove each worker independently:
1. Acquires only its own eligible task.
2. Records a unique run ID, lease/heartbeat and bounded attempt.
3. Recovers an expired lease without duplicating side effects.
4. Enforces its role-specific operation allowlist and permission boundary.
5. Persists structured success/failure evidence.
6. Stops safely on missing inputs, credentials, provider errors, policy violations or uncertain outcomes.
7. Passes unit, integration, concurrency and recovery tests.
8. Runs successfully through the actual scheduled/event-triggered workflow.

**Evidence obtained:** all sixteen workers completed one controlled manual matrix run (#49123383359). Eleven tasks were marked VERIFIED and five were correctly BLOCKED because their smoke-test evidence flags were deliberately false. This is proof of one bounded handler execution per role, not proof of recurring operation, LLM reasoning or live commerce.

## Deployment sequence

1. Verify scheduled recurrence, lease recovery and concurrency behaviour.
2. Repair and verify the Security Actions workflow; confirm branch protection and secret handling.
3. Connect an approved AI provider only if a genuinely LLM-powered agent network is required and a no-cost option is available.
4. Configure development and staging credentials without exposing secrets.
5. Connect one payment provider and one fulfilment provider in test mode.
6. Verify signed webhooks, idempotency, stock reservation, refund/error handling and reconciliation.
7. Complete staging end-to-end testing with no real customer impact.
8. Obtain explicit approval for the specific production account, scope and release.
9. Deploy with monitoring, rollback and evidence capture enabled.

## Operating rule

`CORRECT -> COMPLETE -> CONNECTED -> WORKING -> LIVE -> MEASURED -> EVIDENCE CAPTURED`

Any missing gate remains BLOCKED. Do not label the core or agents LIVE based on documentation, mocks, issue labels or successful unit tests alone.

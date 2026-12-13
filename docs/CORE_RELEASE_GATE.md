# ULTRON Core Production Release Gate

## Release decision

**Current decision: BLOCKED — DO NOT DEPLOY TO PRODUCTION.**

The repository is a tested foundation, not a live commerce operating system. The sixteen-role handler expansion is being developed on `feature/ultron-16-agent-runtime`; it is not yet evidence of sixteen operational AI agents or a production-ready commerce system.

## Mandatory release gates

| Gate | Required evidence | Current status |
| --- | --- | --- |
| Core controller | Secure runtime, validated configuration, task lifecycle, crash recovery and health checks | PARTIAL — bounded controller and best-effort five-minute workflow configured on a feature branch; schedule is not active until merge and has not been runtime-verified |
| Sixteen role workers | Separate queues, worker identities, permissions, leases, retries, tests and audit records | PARTIAL — sixteen deterministic role handlers and controller tests pass CI on `feature/ultron-continuous-controller`; full live acceptance and default-branch activation remain outstanding |
| Shared knowledge | Cross-agent handovers, versioning, safe retention and access controls | PARTIAL — issue #76 ledger, trusted-author filtering and allowlisted metadata pass CI; live scheduled exchange is not yet verified |
| Make heartbeat | Cycle heartbeat, durable event record and monitoring | PARTIAL — existing active Make webhook/Data Store found; encrypted GitHub secret configured; six-hour quota guard in code; zero executions/records until first live controller cycle |
| AI execution adapters | Approved provider, credentials in secret storage, rate limits and failure handling | BLOCKED — no approved AI provider connected; current handlers are deterministic, not AI reasoning agents |
| Payment | Provider adapter, signed webhook verification, idempotency, amount/currency/order matching and settlement reconciliation | BLOCKED — no live provider adapter |
| Fulfilment | Supplier/carrier adapter, verified dispatch response and delivery confirmation | BLOCKED — no live provider adapter |
| Inventory | Authoritative supplier stock, price and availability checks; reservation and rollback | BLOCKED — no live supplier feed |
| Customer acquisition | Approved channel, compliant consent and message controls | BLOCKED — no live customer channel |
| Security | Secret storage, least privilege, branch protection, dependency/secret scanning and incident response | PARTIAL — repository controls exist; account-level settings need verification |
| Operations | Monitoring, alerting, backups, restore test, log retention and rollback | BLOCKED — not production-proven |
| Financial controls | No-spend default, explicit approvals, reconciled ledger and evidence capture | PARTIAL — policy documented; live ledger integration absent |

## Known code safety constraints

- Predictable test payment tokens are permitted only outside production.
- Production dispatch is blocked unless a real carrier adapter is explicitly supplied.
- Locally generated test tracking identifiers are not evidence of real shipment.
- A configured adapter still needs a real provider integration test; a callback alone is not proof of carrier acceptance.
- No payment, dispatch, sale or delivery is VERIFIED from a local test.

## Sixteen-agent acceptance test

Before calling all sixteen agents operational, prove each worker independently:
1. Acquires only its own eligible task.
2. Records a unique run ID, lease/heartbeat and bounded attempt.
3. Recovers an expired lease without duplicating side effects.
4. Enforces its role-specific operation allowlist and permission boundary.
5. Persists structured success/failure evidence.
6. Stops safely on missing inputs, credentials, provider errors, policy violations or uncertain outcomes.
7. Passes unit, integration, concurrency and recovery tests.
8. Runs successfully through the actual scheduled/event-triggered workflow.

The sixteen-role/controller feature branch passed Ruff, the full pytest suite and repository policy validation in GitHub Actions run 49134610187 (94 tests). The recurring workflow is configured for five-minute best-effort cycles, but the workflow is not active until merged to the default branch. After merge, verify an actual scheduled or issue-triggered run, shared-ledger writes/reads, contention behavior and safe recovery. A passing handler test is not evidence of an LLM-powered agent or live external integration.

## Deployment sequence

1. Review and merge the sixteen-role/controller feature branch to the default branch after approval.
2. Verify an actual scheduled or issue-triggered controller run and shared-ledger exchange.
3. Pass unit, integration, concurrency, security and recovery tests.
4. Configure development and staging credentials without exposing secrets.
5. Connect one payment provider and one fulfilment provider in test mode.
6. Verify signed webhooks, idempotency, stock reservation, refund/error handling and reconciliation.
7. Complete staging end-to-end testing with no real customer impact.
8. Obtain explicit approval for the specific production account, scope and release.
9. Deploy with monitoring, rollback and evidence capture enabled.

## Operating rule

`CORRECT -> COMPLETE -> CONNECTED -> WORKING -> LIVE -> MEASURED -> EVIDENCE CAPTURED`

Any missing gate remains BLOCKED. Do not label the core or agents LIVE based on documentation, mocks, issue labels or successful unit tests alone.

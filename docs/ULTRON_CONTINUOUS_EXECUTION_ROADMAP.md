# ULTRON continuous execution roadmap

Last updated: 2026-12-27
Implementation branch: `feature/shared-execution-ledger`
Operating rule: `INSPECT → IDENTIFY FLAWS → REPRODUCE → FIX → TEST → VERIFY → COMPLETE → NEXT STAGE`

## Operating contract

- One shared, durable execution ledger is the source of truth for task state, events, evidence, pipeline progression and recovery.
- Four bounded runtime workers serve the registered departments; departments delegate through the ledger rather than spawning unbounded agents.
- Independent pipelines progress concurrently. A verified stage atomically enqueues its next eligible stage.
- Every stage must have explicit acceptance evidence. A code merge, green unit test or scheduled workflow is not proof of a live production service.
- No paid fallback, purchases, subscriptions, pre-funding or spending. External communications, publishing, legal commitments, customer-data disclosure and payments retain explicit approval gates.
- Existing workflows and production operations must not be removed or silently redirected during migration.

## Standard work template

For every roadmap stage:

1. **Inspect:** read the current implementation, contracts, workflows, configuration and evidence.
2. **Identify flaws:** record failure modes, unsafe defaults, missing integrations and operational dependencies.
3. **Reproduce:** add a failing test or controlled simulation for each fixable defect.
4. **Fix:** implement the smallest safe change on the feature branch.
5. **Test:** run targeted tests, the full test suite, lint, security and repository policy checks.
6. **Verify:** inspect the resulting workflow run, test output, logs and observable state.
7. **Complete:** mark complete only when all acceptance criteria are met; otherwise mark BLOCKED or NOT VERIFIED with the exact dependency.
8. **Next:** automatically progress to the next eligible engineering task without waiting for a daily schedule.

## Workstreams and acceptance gates

### 1. Agent network and shared state

**Target:** all registered departments communicate through the shared ledger, delegate work, preserve event history and recover safely from failures.

Acceptance:
- Every registered department maps to an authorised bounded worker.
- Task claims and state transitions are atomic under concurrent workers.
- Failure events are durable, retries are bounded and backoff is enforced.
- Expired worker leases can be detected and recovered without duplicating completed work.
- Approval-held tasks can resume only with a signed HMAC receipt from a trusted owner-approval service.
- Independent verification is required before pipeline advancement.
- A multi-worker integration test proves two or more workers can process independent pipelines concurrently.
- A persistent private database volume, backups, monitoring and service supervision are deployed and tested.

Current evidence:
- SQLite-backed task, event and pipeline records exist.
- Four bounded workers route the registered departments.
- Claim, output and verification paths use transaction guards.
- Failure transition previously read state outside its write transaction and could overwrite a concurrent successful output. This was repaired on this branch using an atomic transaction and conditional update.
- Failed tasks now receive bounded exponential retry delay (30 seconds, doubling to a 15-minute maximum) and are not redispatched before the delay expires.
- Claimed tasks receive a five-minute lease; expired RUNNING tasks are atomically recovered to FAILED, audited and retried only after backoff.
- Approval-held tasks now require a signed HMAC receipt before they can resume; the trusted approval service and secret provisioning are not deployed.
- Latest verified code head `1c8ef50124ef21738ad059ce15674bf4d28c62f5` passed CI lint, the full test suite, synthetic finance/publishing controls and repository policy validation (run `52089906160`). The security scan for this head is still running. Persistent production host, backup/restore and live multi-worker service remain NOT VERIFIED.

### 2. Shared AI inference and monthly budget

**Target:** one centrally enforced monthly ceiling of 7,000 explicitly defined credits, shared by every worker and pipeline.

Acceptance:
- Define the provider, the provider's exact credit unit, monthly reset timezone and source of authoritative usage data.
- Reserve estimated usage atomically before every inference call.
- Reconcile actual provider-reported usage after each call; release unused reservations and retain usage records.
- Deny requests before network access when the monthly ceiling would be exceeded.
- Fail closed on missing, malformed, stale or unavailable pricing/usage data.
- No paid model, paid fallback, automatic top-up or credit purchase.
- Tests prove concurrent requests cannot exceed the monthly budget and that month-boundary handling is deterministic.

Current evidence:
- OpenRouter adapter is opt-in and currently selects explicitly allowlisted `:free` models after verifying prompt and completion prices are zero.
- Provider errors do not trigger a fallback.
- A shared 7,000-credit ledger is NOT implemented. OpenRouter token usage is not automatically equivalent to the user's credit unit. Do not guess the conversion or enable inference against an undefined budget.

### 3. Continuous opportunity discovery and allocation

**Target:** independently discover, validate, score, deduplicate and allocate opportunities to the correct revenue stream.

Acceptance:
- Source adapters have documented terms, rate limits and freshness.
- Each opportunity stores source URL, observed timestamp, eligibility, evidence, confidence, estimated effort, risk and owner stream.
- Deduplication and scoring are deterministic and auditable.
- Allocation is idempotent; retries cannot create duplicate pipelines.
- Discovery failures are visible and recoverable.
- Human approval gates remain for outreach, applications, contracts, spending and sensitive disclosures.
- A scheduled/continuous integration test demonstrates a complete discovery-to-verified-queue cycle.

Current evidence:
- Shared pipeline and task primitives exist.
- A live, continuous discovery and allocation service is NOT VERIFIED.

### 4. Revenue lifecycle and payment reconciliation

**Target:** record the full customer lifecycle from prospect through independently confirmed receipt.

Acceptance:
- Durable records for prospect, qualification, customer, proposal, approval, delivery, invoice and payment.
- Unique external identifiers and idempotency keys prevent duplicates.
- Invoices and payment claims are not marked paid based on an agent assertion.
- Receipt is reconciled against authoritative provider/bank evidence or an approved accounting source.
- Refunds, chargebacks, failed payments and partial payments have explicit states.
- Financial actions remain approval-gated.
- Synthetic end-to-end tests and a separately approved live sandbox verification pass.

Current evidence:
- Safety controls and synthetic finance dry-run exist.
- Live CRM, invoicing and payment integrations and independent receipt reconciliation are NOT VERIFIED.

### 5. Publishing integrations

**Target:** reliable, auditable publishing to each explicitly approved social account.

Acceptance:
- Confirm each platform account identity, permissions, scopes and token expiry.
- Validate media format, caption, link, disclosures and platform-specific constraints before publishing.
- Require approval before first live post per account and preserve the approved content scope.
- Record the platform post ID, URL, timestamp and response as a publishing receipt.
- Use idempotency keys, bounded retry/backoff and duplicate-post protection.
- Distinguish queued, submitted, published, rejected, expired-token and unknown outcomes.
- Reconcile platform-side post status and surface failures for review.
- Test with non-public/draft mode first; only then perform an explicitly approved live publication.

Current evidence:
- Synthetic publishing controls are tested in CI.
- Live account permissions, token validity and platform publishing receipts are NOT VERIFIED.

## Release sequence

| Stage | Deliverable | Exit condition |
|---|---|---|
| 0 | Repository and workflow baseline | Current branch, PR, CI, security and policy evidence recorded |
| 1 | Atomic task failure and retry recovery | Race tests, bounded backoff and regression suite pass |
| 2 | Shared budget controller | Provider credit unit defined; concurrent cap tests pass |
| 3 | Multi-worker durable runtime | Persistent host, leases, restart recovery, backups and integration test pass |
| 4 | Opportunity engine | Source-backed opportunities flow to deduplicated allocated pipelines |
| 5 | Revenue lifecycle | Prospect-to-receipt lifecycle reconciles against authoritative evidence |
| 6 | Publishing engine | Account permissions, idempotent publishing and receipts verified |
| 7 | Production acceptance | All five workstreams independently verified with operational evidence |

## Current release status (2026-12-27)

- Stage 0: PARTIAL — repository baseline and workflow checks inspected; production branch protection still requires verification.
- Stage 1: VERIFIED ON FEATURE BRANCH — atomic failure transition, bounded retry backoff, five-minute leases, stale-lease recovery and HMAC-signed approval resumption added; CI lint, full tests, safety dry-run and repository policy checks passed on `1c8ef50124ef21738ad059ce15674bf4d28c62f5`. Security scan remains pending; merge/release is not approved by this status.
- Stage 2: BLOCKED — provider credit unit and authoritative monthly allowance semantics are not established.
- Stage 3: BLOCKED — task-level lease recovery and approval-resumption code are implemented and tested, but the persistent production host, trusted approval service, durable backups, monitoring and process supervision are not provisioned.
- Stage 4: PARTIAL — five approved stream definitions and an idempotent bootstrap are implemented and tested; live source adapters, continuous discovery, evidence-backed scoring, deduplication and autonomous allocation remain NOT VERIFIED.
- Stage 5: NOT VERIFIED — no live customer/payment reconciliation evidence.
- Stage 6: NOT VERIFIED — no live platform permission or publishing receipt evidence.
- Stage 7: NOT COMPLETE — requires all preceding acceptance gates.

## Required status vocabulary

- **READY:** prerequisites and permissions are present; work can start.
- **RUNNING:** execution is currently active.
- **VERIFIED:** acceptance criteria passed with inspectable evidence.
- **BLOCKED:** a named external dependency or permission prevents progress.
- **NOT VERIFIED:** implementation or claim exists but evidence is insufficient.
- **COMPLETE:** reserved for a workstream whose full acceptance gate is verified.

Never convert BLOCKED or NOT VERIFIED to COMPLETE to make the dashboard appear green.

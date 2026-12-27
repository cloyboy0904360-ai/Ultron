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

## 80% engineering-readiness milestone

**Purpose:** reach a defensible 80% engineering-readiness checkpoint across all five income streams without misrepresenting unfinished live operations. This is not a claim that the business is earning, publishing live, or fully autonomous. Live operation remains a separate acceptance gate.

### Measurement rule

Score five workstreams equally at 20 points each. Each workstream has four evidence-backed controls worth five points apiece (20 controls total). A control earns points only when its acceptance evidence is present in the repository, automated test output, or independently inspectable provider/runtime evidence. Planned work, code presence without tests, synthetic tests presented as live evidence, and operator assertions earn zero.

The 80% checkpoint requires:
- At least 16 of 20 controls verified (80/100 points).
- At least 3 of 4 controls verified in **each** of the five workstreams.
- All critical safety controls passed: no paid fallback, no spend without approval, no external action without its required approval, no duplicate task/post/customer/payment record on retry, and no inference request allowed to exceed the configured budget.
- Every unpassed control has a named owner, exact blocker, next action and status. No status may be promoted without evidence.

### Controls required for the checkpoint

#### Workstream 1 — Agent network and shared state (20 points)
1. Atomic task claim/state transitions proven under concurrent workers.
2. Retry/backoff and expired-lease recovery proven by tests without duplicate completion.
3. Verified stage completion atomically enqueues the next eligible stage; failed verification does not advance.
4. Multi-worker restart/recovery integration test passes against a persistent database volume, with backup/restore evidence.

#### Workstream 2 — Shared inference and 7,000-credit budget (20 points)
1. Provider, exact credit unit, allowance period and reset timezone are explicitly configured from authoritative provider documentation/account evidence.
2. Shared atomic reservation prevents concurrent overspend.
3. Actual usage is reconciled from provider-reported usage; unused reservations are released.
4. Fail-closed tests prove the system denies calls at/over cap and on missing, stale or unavailable usage data; no paid fallback or top-up path exists.

**Hard dependency:** do not invent a credit-to-token conversion. Until the user confirms the provider and its definition of one credit, this workstream cannot pass its first control and inference must remain disabled or safely restricted to a separately approved zero-cost test mode.

#### Workstream 3 — Opportunity discovery and allocation (20 points)
1. At least two permitted no-cost source adapters document terms, rate limits and freshness.
2. Opportunities persist source URL, observed time, evidence, eligibility, confidence, effort, risk and owning stream.
3. Deduplication, deterministic scoring and idempotent allocation pass repeat/retry tests.
4. A controlled end-to-end run discovers, validates, scores and queues opportunities across the five streams; failures are visible and recoverable.

#### Workstream 4 — Revenue lifecycle and payment evidence (20 points)
1. Prospect, qualification, customer, proposal, approval, delivery, invoice and payment states have durable schemas and transition rules.
2. Unique external IDs and idempotency tests prevent duplicate customer, invoice and payment records.
3. Synthetic tests cover partial payment, failed payment, refund and chargeback states without marking an assertion as a receipt.
4. At least one approved sandbox or read-only provider reconciliation test proves payment status is derived from authoritative provider evidence; no live charge or payment action is permitted without explicit approval.

#### Workstream 5 — Publishing integrations (20 points)
1. Account identity, scopes, permissions and token-expiry checks are implemented for each platform targeted in the approved scope.
2. Media/caption/link/disclosure validation and approval holds pass tests before submission.
3. Draft/private-mode or provider test-mode submission returns a traceable receipt; no public post is made during this milestone without explicit approval.
4. Idempotency, bounded retries, expired-token and unknown-outcome handling prevent duplicate publication and surface failures.

### Execution order to reach 80%

1. **Re-baseline first:** inspect the current branch, open PR, CI/security runs, existing issues, all five stream configs, tests and runtime prerequisites. Update this roadmap with current SHAs and evidence; do not assume prior run statuses are still current.
2. **Close the agent-core gate:** finish missing atomic progression, concurrency, persistent-volume, restart, backup/restore and multi-worker tests. Keep existing workflows intact.
3. **Resolve and implement the budget gate:** obtain the provider and exact credit-unit definition from the owner; inspect authoritative usage APIs; implement atomic reservation/reconciliation and hard-deny behavior. If the provider detail is unavailable, record BLOCKED and continue only on independent workstreams.
4. **Build opportunity flow:** implement permitted no-cost source adapters, evidence-backed scoring, deduplication, allocation and recovery; run a controlled discovery-to-queue test.
5. **Complete revenue evidence flow:** finish durable lifecycle transitions, idempotency and synthetic edge cases; add an approved sandbox/read-only reconciliation path. Do not initiate charges or payments.
6. **Complete publishing preparation:** implement account permission checks, validation, approval holds, draft/private test path, receipt capture, retry and reconciliation. Do not publish publicly without explicit approval.
7. **Run cross-stream acceptance:** run independent pipelines concurrently through shared workers; inject worker crash, provider timeout, stale token, duplicate event, budget exhaustion and verification failure; prove recovery and no unsafe side effects.
8. **Score the checkpoint:** attach a control-by-control evidence table, CI/security links, commit SHAs and runtime observations. Claim 80% only when the 16/20 threshold, 3/4 minimum per stream and all critical safety controls pass. Otherwise report the actual score and blockers.

### Required completion report

For each of the 20 controls record: `control_id`, `workstream`, `status` (READY/RUNNING/VERIFIED/BLOCKED/NOT VERIFIED), evidence URL or test name, commit SHA, last verified timestamp, blocker and next action. Report both the weighted score and the count of controls passed. Keep engineering readiness separate from live-revenue, live-publishing and production-autonomy status.

## Fresh 80% milestone evidence audit (2026-12-27)

**Audited branch head:** `c4d1903bad5e8f2c46ffc4659316c9b6f222057b`

**Fresh GitHub Actions evidence on this head:**
- CI: PASS — run [52090815631](https://github.com/cloyboy0904360-ai/Ultron/actions/runs/52090815631).
- Security: PASS — run [52090815652](https://github.com/cloyboy0904360-ai/Ultron/actions/runs/52090815652).
- Approval Controls: PASS — run [52090815637](https://github.com/cloyboy0904360-ai/Ultron/actions/runs/52090815637).
- Optional LLM CLI Install Check: PASS — run [52090815609](https://github.com/cloyboy0904360-ai/Ultron/actions/runs/52090815609).

These are repository/CI checks. They do not prove production hosting, live provider access, external account permissions, customer activity or receipts.

### Evidence-backed score

**Current verified controls: 3 of 20 = 15%.** The score is intentionally conservative. Each control is worth five percentage points and is counted only when its complete acceptance statement has evidence.

| Workstream | Verified controls | Score | Status |
|---|---:|---:|---|
| Agent network and shared state | 3/4 | 15/20 | PARTIAL |
| Shared inference and 7,000-credit budget | 0/4 | 0/20 | BLOCKED / NOT VERIFIED |
| Opportunity discovery and allocation | 0/4 | 0/20 | NOT VERIFIED |
| Revenue lifecycle and payment evidence | 0/4 | 0/20 | NOT VERIFIED |
| Publishing integrations | 0/4 | 0/20 | NOT VERIFIED |
| **Total** | **3/20** | **15/100** | **NOT AT 80%** |

### Control-by-control evidence

| Control | Status | Evidence / blocker |
|---|---|---|
| Agent 1 — concurrent atomic task state transitions | VERIFIED | `tests/test_execution.py::test_only_one_concurrent_output_transition_can_win` and `test_failure_and_output_race_has_one_atomic_winner`; transaction-guarded state changes in `ultron/execution.py`. |
| Agent 2 — bounded retry and expired-lease recovery | VERIFIED | `tests/test_execution.py::test_retries_are_bounded_backed_off_and_audited`, `test_expired_worker_lease_is_recovered_and_retried_after_backoff`, and `test_unexpired_worker_lease_is_not_recovered`. |
| Agent 3 — verified stage auto-advance and failed-verification hold | VERIFIED | `tests/test_rolling.py::test_verified_stage_automatically_creates_next_stage_for_existing_worker` and `test_pipeline_does_not_advance_without_independent_verification`. |
| Agent 4 — persistent production volume, restart and backup/restore | NOT VERIFIED | Local temporary-database tests are not production volume, backup/restore or host-restart evidence. |
| Budget 1 — provider, exact credit unit, allowance and reset boundary | BLOCKED | Owner has not yet identified the provider and authoritative meaning of one credit. |
| Budget 2 — atomic shared reservations | NOT VERIFIED | No shared budget reservation ledger exists. |
| Budget 3 — provider usage reconciliation | NOT VERIFIED | No authoritative provider credit-usage reconciliation exists. |
| Budget 4 — cap enforcement and fail-closed budget tests | NOT VERIFIED | Free-model allowlisting is not a 7,000-credit budget controller. |
| Opportunity 1 — two permitted source adapters with terms/rate/freshness | NOT VERIFIED | Existing Hacker News RSS and GitHub Trending collectors exist, but source terms, rate limits and freshness policy are not documented and verified as a compliant adapter contract. |
| Opportunity 2 — complete persisted opportunity evidence schema | NOT VERIFIED | Existing market signals and static opportunity hypotheses do not persist all required eligibility, confidence, effort, risk and stream ownership fields. |
| Opportunity 3 — deterministic deduplication and idempotent pipeline allocation | NOT VERIFIED | Deterministic static ranking exists; end-to-end deduplication and idempotent allocation to pipeline records do not. |
| Opportunity 4 — discovery-to-queue end-to-end run | NOT VERIFIED | No inspectable end-to-end discovery, validation, scoring and allocation run exists. |
| Revenue 1 — complete lifecycle states and durable records | NOT VERIFIED | Existing GTM states do not yet represent the full customer, proposal, delivery, invoice and payment lifecycle. |
| Revenue 2 — customer/invoice/payment idempotency | NOT VERIFIED | Duplicate GTM record IDs and finance receipts are rejected, but customer, invoice and payment integration idempotency is not implemented. |
| Revenue 3 — synthetic payment edge cases | NOT VERIFIED | Partial payment, failed payment, refund and chargeback coverage is incomplete. |
| Revenue 4 — authoritative payment reconciliation | NOT VERIFIED | Current evidence fields can be supplied by an operator; no authoritative provider/bank read-only reconciliation is connected. |
| Publishing 1 — per-platform identity, scopes and token expiry | NOT VERIFIED | No live account permission/token evidence for the approved platforms. |
| Publishing 2 — content validation and approval holds | NOT VERIFIED | Basic publication authorisation/disclosure checks exist; full media, caption, link and per-account approval validation is incomplete. |
| Publishing 3 — draft/test submission receipt | NOT VERIFIED | No platform draft/private/test submission receipt is captured. |
| Publishing 4 — idempotent retries and outcome reconciliation | NOT VERIFIED | No live platform adapter with duplicate protection, token-expiry and unknown-outcome reconciliation is verified. |

### Next eligible work and blockers

1. Continue agent-network integration work that does not require a production host; add a true concurrent claim test and prepare deployment/backup evidence requirements. The production-host control remains NOT VERIFIED until a persistent private host and restore test exist.
2. Keep the 7,000-credit budget workstream BLOCKED at provider semantics. Do not guess a provider, credit conversion or reset timezone. Once the owner identifies the provider and unit, inspect its authoritative usage API before enabling inference.
3. Extend the existing no-cost market signal collectors into a documented, source-compliant opportunity intake with durable evidence, deterministic deduplication and idempotent allocation into the five existing stream pipelines.
4. Extend GTM records and tests for customer/proposal/delivery/invoice/payment states, duplicate handling and payment edge cases; keep authoritative receipt reconciliation NOT VERIFIED until a read-only provider source is connected.
5. Extend publishing preparation and test adapters for permission checks, draft/private receipts, idempotency and token failure states. Keep all public publishing behind explicit approval.

**80% gate remains unmet.** The milestone cannot be claimed until at least 16/20 controls pass and every workstream has at least 3/4 verified controls, with all critical safety controls passing. This audit does not change production or external integrations.

## Required status vocabulary

- **READY:** prerequisites and permissions are present; work can start.
- **RUNNING:** execution is currently active.
- **VERIFIED:** acceptance criteria passed with inspectable evidence.
- **BLOCKED:** a named external dependency or permission prevents progress.
- **NOT VERIFIED:** implementation or claim exists but evidence is insufficient.
- **COMPLETE:** reserved for a workstream whose full acceptance gate is verified.

Never convert BLOCKED or NOT VERIFIED to COMPLETE to make the dashboard appear green.

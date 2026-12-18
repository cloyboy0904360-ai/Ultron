# ULTRON agent-to-agent failure and recovery protocol

## Purpose
A failed task must not disappear as a bare FAILED status. ULTRON must preserve the failure evidence, route a bounded diagnostic task to the correct core worker, and keep the original task blocked until a verified repair and successful re-run exist.

## Required sequence
1. Worker captures a privacy-safe failure record: parent issue, core agent, operation, attempt, exception class, redacted error, run ID and affected component.
2. Worker marks the original task BLOCKED/FAILED accurately and creates one idempotent diagnostic child task.
3. Diagnostic child is routed to OPERATIONS (FORGE capability) for code/workflow failures, COMMERCE for product/data validation failures, REVENUE for research/content routing failures, or FINANCE_CONTROL for measurement/reconciliation failures.
4. The receiving worker reads the parent evidence, classifies root cause, identifies the smallest safe correction, and records evidence and exact next action.
5. Code defects require a feature-branch patch plus a regression test. Configuration defects require a validated config diff. External access/approval defects remain AWAITING APPROVAL or ACCESS UNAVAILABLE.
6. The original task may be retried only after the repair is recorded. Retry count is bounded; use backoff for transient failures. Never retry a permanent validation or permission error blindly.
7. The original task becomes VERIFIED only after the original operation succeeds and its evidence passes validation.

## Idempotency and safety
- Diagnostic child creation must use the existing stable delegation idempotency key.
- No unbounded retry loops. Preserve attempt history and stale-lease recovery.
- No agent may grant itself permissions, reveal secrets, execute arbitrary shell/code, publish, message, register accounts, spend money, or change production configuration.
- AI analysis, when configured, is advisory only and must never be treated as a code patch or execution result.
- If diagnosis cannot identify a safe correction, leave the parent BLOCKED with a clear reason and required human approval.

## Acceptance tests
- A transient failure retries within the configured attempt limit.
- A permanent validation or permission failure does not loop.
- A failure creates one diagnostic child even if the parent is retried.
- Diagnostic child routes to the correct existing core worker.
- A diagnostic result does not falsely mark the parent task complete.
- Stale leases are reclaimed without duplicate side effects.
- Failure evidence redacts secrets and direct personal contact data.
- No publication, account change, paid action or production deployment occurs during tests.

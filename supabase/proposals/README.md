# ULTRON Supabase ledger proposal — NOT DEPLOYED

This folder is a proposal-only development artifact on
`feature/supabase-ledger-private-schema-proposal`. It is deliberately outside
`supabase/migrations/` so it cannot be picked up as a normal deployment
migration. No SQL in this folder has been applied to a hosted Supabase
project. Do not copy it into a production migration directory until the
inventory, security review and isolated test gates pass.

## Current evidence and hard blocker

A read-only inspection of the connected Supabase project on 2026-12-28
reported `ACTIVE_HEALTHY`. The inventory found no application-owned ULTRON
tables or `ultron_private` schema, no project migrations, and no Edge
Functions. The proposal has not changed any hosted schema, data, grants,
policies, secrets or functions.

Project-specific database identifiers and detailed access-control findings
are intentionally not reproduced in this public repository. Keep any
restricted infrastructure inventory in an owner-controlled private record.

## Mapping from the existing SQLite execution ledger

The existing ULTRON execution implementation in PR #182 has three core
records: `tasks`, `task_events` and `pipelines`. It also implements bounded
attempts/backoff, lease expiry and per-attempt lease fencing, signed approval
receipts, independent AUDITOR verification, and synthetic regression tests.

The proposal maps these responsibilities to:

| Proposed PostgreSQL table | Purpose |
| --- | --- |
| `ultron_private.tasks` | Task state, worker ownership, attempts, retry time, lease expiry/token hash and encrypted payload fields |
| `ultron_private.pipelines` | Independent pipeline state, stage index and encrypted stage definitions |
| `ultron_private.task_events` | Append-only event records with metadata-only JSON |
| `ultron_private.approval_receipts` | Exact action/payload hash, approver, reference, expiry and signature digest |
| `ultron_private.approval_consumptions` | Single-use consumption record for an approval receipt |
| `ultron_private.auditor_verifications` | Independent AUDITOR evidence hash, signature digest and decision |

The schema is private and not intended for the Supabase Data API. Client roles
`anon` and `authenticated` receive no schema usage or table grants. The
server-side `service_role` receives only the table operations needed by the
worker; audit, approval and AUDITOR records are insert-only for that role.
RLS is enabled and forced on every proposed table, with no client policies.

## Important gaps — this is not yet an executable adapter

This first proposal creates storage structures only. It does **not** yet
implement transactional claim/lease RPCs, lease-fenced output/failure
transitions, bounded retry/recovery functions, pipeline advancement, or
approval/AUDITOR signature verification. Those operations must be implemented
with atomic PostgreSQL transactions and tested under contention before any
worker is connected. The database must store only a SHA-256 hash of the lease
token; the raw token is returned only to the trusted worker for that attempt.

The encrypted payload columns require application-layer authenticated
encryption (AES-256-GCM or an equivalent reviewed construction). The
encryption key must be a dedicated server-side secret, separate from the
Supabase service-role key, approval HMAC secret and AUDITOR HMAC secret.
Never store those secrets in the database, source code, GitHub Issues or logs.
The event `details` field is metadata only; objectives, inputs, applicant
information, raw errors, credentials and other sensitive payloads must never
be placed there.

The proposed grants are not a substitute for key isolation or service-role
protection. Supabase `service_role` bypasses RLS, so its key must remain
server-side and be available only to the trusted worker runtime. Insert-only
grants do not constitute a cryptographically immutable audit log. Production
will need off-host backups, tested restores, monitoring and an independently
verified audit-integrity mechanism.

## Test plan

`tests/ultron_ledger_security_test.sql` contains 56 pgTAP assertions for
schema/table presence, RLS coverage, client-role denial, least-privilege
worker grants, append-only evidence tables and synthetic task/pipeline/
approval/AUDITOR records. Its fixtures are deterministic synthetic bytes and
identifiers and are rolled back at the end.

The existing PR #182 Python suite separately covers persistence across
instances, worker ownership, approval holds, signed approval, independent
AUDITOR verification, bounded retries/backoff, expired-lease recovery,
lease fencing, concurrent output races and pipeline progression. Those tests
are repository-level SQLite tests; they do not validate this PostgreSQL
proposal.

The PostgreSQL migration and pgTAP suite have been executed in the disposable
local Supabase environment by GitHub Actions; the dedicated run
52235397713 passed all 56 assertions and database lint. No billable Supabase
branch or new project was created for testing. These results validate the
proposal in an isolated local environment only; they are not proof of
production database security or a production deployment.

## Gates before any production proposal

1. The target project is confirmed healthy before any database inspection.
2. A read-only inventory of schemas, tables, constraints, indexes, migrations,
   extensions, policies, grants, functions, views and exposed schemas is
   completed in a restricted record.
3. Existing object-name collisions and current project data are understood.
4. SQL is adapted to the observed project state; no destructive changes.
5. Disposable local/test database migration and all pgTAP tests pass.
6. PostgreSQL adapter tests prove atomic claim, fencing, retries, approvals,
   AUDITOR separation, pipeline advancement and restart recovery.
7. Security/performance/health advisories are reviewed and resolved or
   explicitly accepted.
8. Backup/restore, monitoring, quota guards and zero-cost limits are verified.
9. Independent review is complete.
10. Only then prepare a separate, explicit production migration proposal.

Until all gates pass, production remains **NOT VERIFIED** and the existing
GitHub Issues worker remains unconnected to Supabase.

## Isolated CI execution

A GitHub Actions workflow creates a temporary Supabase CLI project in the
runner's temp directory, copies only the proposal migration and pgTAP tests,
starts a local Supabase stack, applies the proposal locally, runs
`supabase test db`, runs database lint, and stops the local stack. It has no
hosted project reference, no Supabase access token and no remote deployment
command. The dedicated workflow run 52235397713 completed successfully:
all 56 pgTAP assertions passed, database lint reported no schema errors, and
the disposable stack stopped. General CI, Security and Approval Controls also
passed on the previously inspected PR head. A documentation-only correction
is now being checked by the current PR CI/security/approval rerun.

This workflow does not create a Supabase cloud branch or modify the connected
hosted project.

# ULTRON Supabase ledger proposal — NOT DEPLOYED

This folder is a proposal-only development artifact on
`feature/supabase-ledger-private-schema-proposal`. It is deliberately outside
`supabase/migrations/` so it cannot be picked up as a normal deployment
migration. No SQL in this folder has been applied to the connected Supabase
project. Do not copy it into a production migration directory until the
inventory, security review and isolated test gates pass.

## Current evidence and hard blocker

The connected project is `Scottispride` (`kqmtwhcgtnfkpmoxfqci`), region
`eu-west-2`, PostgreSQL 17.6.1. The restore request was accepted, but repeated
project checks still report `COMING_UP`. Supabase reports security,
performance and health checks as unavailable while the project is not
`ACTIVE_HEALTHY`. No live tables, migrations, extensions, policies, grants,
functions or data have been inspected. Do not interpret this as an empty
database or a clean security assessment.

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
server-side and be available only to the trusted worker runtime. The table
owner/project owner can still alter data and privileges; insert-only grants
do not constitute a cryptographically immutable audit log. Production will
need off-host backups, tested restores, monitoring and an independently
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

**Neither the pgTAP file nor the PostgreSQL migration has been executed yet.**
The Supabase project is still `COMING_UP`, and no billable Supabase branch or
new project will be created for testing. Run this proposal only against a
disposable local PostgreSQL/Supabase test environment after the migration is
reviewed. A passing static or repository test is not proof of production
database security.

## Gates before any production proposal

1. Project reaches `ACTIVE_HEALTHY`.
2. Read-only inventory of schemas, tables, columns, constraints, indexes,
   foreign keys, migrations, extensions, policies, grants, functions, views,
   exposed schemas and secrets configuration is complete.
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


## Read-only inventory result — 2026-12-28

The connected project reached `ACTIVE_HEALTHY` and was inspected through
catalog-only queries. No production data was selected or changed.

- `public` contains zero base tables/views; no application-owned ULTRON
  tables or `ultron_private` schema exist.
- Supabase migration history returned no project migrations. Platform-owned
  migration tables report 85 Auth versions, 82 Realtime versions and 84 Storage
  versions; these are platform-managed histories, not ULTRON migrations.
- Platform inventory: `auth` 27 tables, `storage` 10, `realtime` 3,
  `vault` 1 base table, and `extensions` 2 monitoring views.
- Installed extensions: `pg_stat_statements 1.11`, `pgcrypto 1.3`,
  `plpgsql 1.0`, `supabase_vault 0.3.1`, and `uuid-ossp 1.1`.
  `pg_cron`, `pg_net`, `pgmq` and `pgtap` are available but not installed
  in the hosted project.
- No Edge Functions and no Vault secret records were found.
- No RLS policies were found in the database. Storage tables have RLS enabled
  and client grants but no policies, so row access is denied by RLS. Eleven
  Auth tables have RLS disabled but no direct table grants to client roles.
  One exception needs an exposure check: `realtime.subscription` has RLS
  disabled and `anon`/`authenticated` SELECT grants; it currently contains
  zero rows. The `realtime` schema is usable by client roles, but its inclusion
  in Data API exposed schemas could not be confirmed. Verify it is not exposed
  before any production use; no grants were changed.
- The five inspected application-facing SECURITY DEFINER functions are in
  Storage/Vault, use restricted search paths, and have restricted execute
  ACLs. `service_role` has BYPASSRLS and can read the Vault decrypted-secrets
  view; keep its key server-side. The Vault currently contains zero secrets.
- Security, performance and health advisor checks completed with no findings.

The API-exposed schema list was not returned by the session-level
`pgrst.db_schemas` setting, so this report does not assert the full Data API
exposure configuration. The public schema is empty and Vault schema usage is
not granted to client roles. One item needs a Dashboard configuration check:
`anon` and `authenticated` have `USAGE` on `extensions`, and `PUBLIC` has
`SELECT` on the two `pg_stat_statements` monitoring views. `extensions` is not
confirmed as a Data API-exposed schema; verify that it is not exposed, or
revoke the client-visible privileges if it is. No privilege changes were made.

The `public` schema currently has no tables, but its default privileges for
both `postgres` and `supabase_admin` grant `anon`, `authenticated` and
`service_role` broad table/sequence privileges and function execution on
future objects. This is a material reason not to put ULTRON tables in
`public`. The proposed migration uses a separate private schema and revokes
client default privileges there; the expanded pgTAP suite tests that boundary.

## Isolated CI execution

A GitHub Actions workflow now creates a temporary Supabase CLI project in the
runner's temp directory, copies only the proposal migration and pgTAP tests,
starts a local Supabase stack, applies the proposal locally, runs
`supabase test db`, runs database lint, and stops the local stack. It has no
hosted project reference, no Supabase access token and no remote deployment
command. The workflow is triggered by pushes to this proposal branch.

This workflow is the intended free, isolated test route. The first run is
still pending/NOT VERIFIED until GitHub Actions reports a result. It does not
create a Supabase cloud branch or modify the connected hosted project.


## Maintenance note

The connected project reports PostgreSQL `17.6.1.166`. Supabase's public
changelog records a later PostgreSQL 17.11 minor release with security fixes.
No upgrade was attempted during this inspection, and the project advisors
returned no findings. Confirm the supported upgrade path in the Dashboard
before scheduling any maintenance.
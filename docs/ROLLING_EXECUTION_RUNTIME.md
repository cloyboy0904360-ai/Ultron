# ULTRON rolling execution runtime

## Operating contract

ULTRON uses one shared execution ledger and the existing four bounded workers: REVENUE, COMMERCE, OPERATIONS, and FINANCE_CONTROL. The fourteen department contracts continue to route work to those four workers. There is no additional worker network.

The rolling transition is:

READY → RUNNING → NOT_VERIFIED → VERIFIED → next stage READY.

ExecutionLedger.verify(..., "auditor", evidence) is the independent-verification gate. Only a successful verification atomically advances the matching pipeline. Incomplete evidence leaves the stage unverified; unrelated pipelines continue independently. A failed or exhausted task does not advance.

## Activation boundary

This change adds a durable SQLite task/pipeline library and five idempotently seedable pipeline definitions. It does **not** replace or modify the current GitHub Issues worker entry point or the scheduled GitHub Actions runtime. The existing worker still reads the GitHub issue queue; it does not yet dispatch from this SQLite ledger.

The ledger has not been provisioned on a persistent private host. On POSIX systems, the ledger enforces a private parent directory (no group/world permissions) and a `0600` database file; an insecure directory is rejected. Do not run it on ephemeral GitHub Actions runners as a production database: their local files disappear when jobs finish. Do not describe the five pipelines as running, AI-executed, market-validated or revenue-generating merely because they have been seeded in a test database.

Before activation, a separate integration must:
- connect the four existing bounded workers to the ledger without bypassing the current authority/approval checks;
- configure a private durable volume, filesystem permissions, service supervision, monitoring, backups and a tested restore;
- provide separate trusted owner-approval and AUDITOR services using distinct HMAC secrets (`ULTRON_APPROVAL_HMAC_SECRET` and `ULTRON_AUDITOR_HMAC_SECRET`); neither signing secret may be exposed to ordinary workers;
- prove concurrency, stale-lease recovery, bounded retry, crash recovery and independent AUDITOR verification end to end;
- retain the £0-upfront rule and keep AI disabled until a no-cost provider is independently verified.

No host, provider, approval service, schedule or production integration is enabled by this change.

## Read-only health reporting

The ledger exposes `health_check()`, which reports SQLite integrity, foreign-key violations, task/pipeline counts, expired leases, exhausted retry budgets and whether the separate owner-approval/AUDITOR signing services are configured. It does not recover leases, claim tasks, print secret values or mutate the ledger. Regression tests verify that an expired lease remains unchanged after a health check.

No periodic monitor, alert delivery, external dashboard or on-call process is configured. The health API is a building block, not evidence of production monitoring.

## Backup and restore boundary

The ledger library now includes manual `backup_ledger(source, destination)` and `restore_ledger(backup, destination)` helpers. They use SQLite's online backup API, verify `integrity_check` and `foreign_key_check`, refuse to overwrite an existing destination, and enforce private POSIX directories/files. Regression tests cover state preservation, corrupt backups, overwrite refusal and permissions.

These helpers are not scheduled and do not provide off-host backup, retention, encryption-key escrow or a rehearsed disaster-recovery service. Those remain deployment gates; a successful unit test is not evidence that production backups are configured.

## Lease fencing

Every claim receives a unique per-attempt lease token. Output and failure transitions must present that exact token while the lease remains valid. When a lease expires and is reclaimed, the previous token is cleared and a new claim receives a different token. A delayed worker from an earlier attempt therefore cannot overwrite the newer attempt's output or failure state. The token is not a substitute for a durable private runtime or independent verification.

## Pipeline API

Pipelines are created through ExecutionLedger.create_pipeline(name, objective, stages). Each stage identifies a registered department_id, objective, optional inputs, optional required_evidence, and optional external_action approval hold. get_pipeline and list_pipelines expose current stage and status.

Example:

    from ultron.execution import ExecutionLedger

    ledger = ExecutionLedger("/var/lib/ultron/ledger.sqlite3")
    lead_pipeline = ledger.create_pipeline(
        "lead-generation",
        "Validate a UK lead-generation service",
        [
            {
                "department_id": "nova",
                "objective": "Research UK customer demand and competitors",
                "required_evidence": ["primary_source_url", "demand_evidence"],
            },
            {
                "department_id": "sales",
                "objective": "Prepare a qualified target-customer offer",
                "required_evidence": ["qualification_method", "offer_draft"],
            },
            {
                "department_id": "forge",
                "objective": "Build and test a working demonstration",
                "required_evidence": ["demo_location", "test_result"],
            },
        ],
    )

The caller must ensure the database is private and the supplied stage inputs contain no customer secrets or sensitive personal data. Do not put real customer records in public GitHub issues, source files or CI artifacts.

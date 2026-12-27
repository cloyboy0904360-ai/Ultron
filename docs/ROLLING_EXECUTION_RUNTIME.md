# ULTRON rolling execution runtime

## Operating contract

ULTRON uses one shared execution ledger and the existing four bounded workers: REVENUE, COMMERCE, OPERATIONS, and FINANCE_CONTROL. The fourteen department contracts continue to route work to those four workers. There is no additional worker network.

The rolling transition is:

READY → RUNNING → NOT_VERIFIED → VERIFIED → next stage READY.

ExecutionLedger.verify(..., "auditor", evidence) is the independent-verification gate. Only a successful verification atomically advances the matching pipeline. Incomplete evidence leaves the stage unverified; unrelated pipelines continue independently. A failed or exhausted task does not advance.

## Start a worker against the shared ledger

Use a persistent, private host volume for the SQLite database. Example path:

    /var/lib/ultron/ledger.sqlite3

Run one process for each existing worker, using the same database path:

    python -m ultron.worker --agent REVENUE --ledger-db /var/lib/ultron/ledger.sqlite3 --execute --continuous
    python -m ultron.worker --agent COMMERCE --ledger-db /var/lib/ultron/ledger.sqlite3 --execute --continuous
    python -m ultron.worker --agent OPERATIONS --ledger-db /var/lib/ultron/ledger.sqlite3 --execute --continuous
    python -m ultron.worker --agent FINANCE_CONTROL --ledger-db /var/lib/ultron/ledger.sqlite3 --execute --continuous

For a non-mutating inspection of the next eligible task, omit --execute and --continuous:

    python -m ultron.worker --agent REVENUE --ledger-db /var/lib/ultron/ledger.sqlite3

The --continuous option requires --execute. Workers poll every five seconds by default and can be stopped with the normal process supervisor. Approval-held tasks can be resumed only through `ExecutionLedger.approve_task` with an HMAC-signed approval receipt and `ULTRON_APPROVAL_HMAC_SECRET` (minimum 32 bytes). Keep this secret exclusively in the trusted owner-approval service; never expose it to ordinary workers, GitHub issues, logs or source control. The repository does not yet provision that approval service, so external-action stages remain held until a trusted integration is configured. Configure a service manager (for example systemd) to restart processes after host reboot or crash. Keep the database outside the repository and restrict filesystem permissions.

## Important deployment boundary

GitHub-hosted Actions runners are ephemeral. Their local SQLite files disappear when jobs finish, so the scheduled GitHub Actions workflow must not be treated as a durable production ledger. Do not configure this continuous mode on ephemeral runners.

A persistent host, private durable volume, service supervision, monitoring, backups, and an approved no-spend model/provider configuration have not yet been provisioned by this code change. Until those exist and are tested, the engine is implemented in the repository but is not a continuously running production service.

AI analysis remains fail-closed when provider configuration is absent or disabled. The workers prepare analysis only; external actions, communications, contract acceptance, spending, payments and sensitive disclosure remain subject to the existing approval controls.

## Seed the five approved income-stream pipelines

After the persistent private database is mounted, seed the five owner-approved income-stream pipelines once:

    python scripts/bootstrap_revenue_pipelines.py --database /var/lib/ultron/ledger.sqlite3

The bootstrap is idempotent: existing pipeline names are not duplicated. It creates the first research task for each approved income stream, assigned through the canonical department registry to the existing four workers. The pipelines remain candidates under validation; their presence does not mean the market research, demonstrations, customer demand or revenue have been verified.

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

"""Polling entry point for ULTRON's four existing bounded execution workers.

Run this process against a persistent, private host volume. GitHub-hosted
ephemeral runners are suitable for CI but are not a durable production ledger.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

from ultron.departments import EXPECTED_RUNTIME_AGENTS
from ultron.execution import ExecutionLedger, SharedExecutionLayer

WORKERS = sorted(EXPECTED_RUNTIME_AGENTS)


def run_once(
    database: str | Path,
    worker: str,
    provider: Any = None,
) -> dict[str, Any]:
    """Poll and run at most one task using an existing ULTRON worker assignment."""
    ledger = ExecutionLedger(database)
    result = SharedExecutionLayer(ledger).run_next(worker, provider=provider)
    if result is None:
        return {"worker": worker.upper(), "status": "IDLE", "processed": 0}
    return {
        "worker": worker.upper(),
        "status": result.status,
        "task_id": result.task_id,
        "department_id": result.department_id,
        "processed": 1,
    }


def run_forever(
    database: str | Path,
    worker: str,
    poll_seconds: int = 5,
) -> None:
    """Continuously poll one existing worker queue until the process is stopped."""
    if type(poll_seconds) is not int or not 1 <= poll_seconds <= 60:
        raise ValueError("poll_seconds must be an integer between 1 and 60")
    while True:
        try:
            result = run_once(database, worker)
            print(json.dumps(result, ensure_ascii=False), flush=True)
            if result["status"] == "IDLE":
                time.sleep(poll_seconds)
        except (OSError, RuntimeError, ValueError, TypeError) as exc:
            print(
                json.dumps(
                    {
                        "worker": worker.upper(),
                        "status": "BLOCKED",
                        "error_type": type(exc).__name__,
                        "error": str(exc)[:500],
                    }
                ),
                file=sys.stderr,
                flush=True,
            )
            time.sleep(poll_seconds)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run one ULTRON bounded worker continuously.")
    parser.add_argument("--worker", required=True, choices=WORKERS)
    parser.add_argument(
        "--database",
        required=True,
        help="SQLite database path on a persistent, private host volume",
    )
    parser.add_argument("--poll-seconds", type=int, default=5)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    if args.once:
        result = run_once(args.database, args.worker)
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result["status"] != "BLOCKED" else 1
    run_forever(args.database, args.worker, args.poll_seconds)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

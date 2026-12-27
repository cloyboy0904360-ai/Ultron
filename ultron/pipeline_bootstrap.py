"""Idempotently seed ULTRON's five owner-approved income-stream pipelines."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from ultron.execution import ExecutionLedger

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "revenue_pipelines.json"


def bootstrap(
    database: str | Path, config_path: str | Path = DEFAULT_CONFIG
) -> list[dict[str, Any]]:
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    if config.get("schema_version") != 1 or not isinstance(config.get("pipelines"), list):
        raise ValueError("unsupported revenue pipeline configuration")
    ledger = ExecutionLedger(database)
    existing = {item["name"] for item in ledger.list_pipelines()}
    results = []
    for definition in config["pipelines"]:
        name = definition["name"]
        if name in existing:
            results.append({"name": name, "status": "EXISTS"})
            continue
        try:
            pipeline = ledger.create_pipeline(
                name,
                definition["objective"],
                definition["stages"],
            )
        except sqlite3.IntegrityError:
            # Another bootstrap may have registered this unique pipeline name
            # after our initial snapshot. Treat only that confirmed race as EXISTS.
            if name not in {item["name"] for item in ledger.list_pipelines()}:
                raise
            existing.add(name)
            results.append({"name": name, "status": "EXISTS"})
            continue
        existing.add(name)
        results.append({
            "name": name,
            "status": "CREATED",
            "pipeline_id": pipeline["pipeline_id"],
            "first_task_id": pipeline["current_task_id"],
            "first_department": pipeline["stages"][0]["department_id"],
        })
    return results

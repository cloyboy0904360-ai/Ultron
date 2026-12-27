"""Idempotently seed ULTRON's five owner-approved income-stream pipelines."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from ultron.execution import ExecutionLedger

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "revenue_pipelines.json"


def bootstrap(database: str | Path, config_path: str | Path = DEFAULT_CONFIG) -> list[dict[str, Any]]:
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
        pipeline = ledger.create_pipeline(
            name,
            definition["objective"],
            definition["stages"],
        )
        existing.add(name)
        results.append({
            "name": name,
            "status": "CREATED",
            "pipeline_id": pipeline["pipeline_id"],
            "first_task_id": pipeline["current_task_id"],
            "first_department": pipeline["stages"][0]["department_id"],
        })
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed ULTRON's five owner-approved income-stream pipelines.")
    parser.add_argument("--database", required=True, help="path on a persistent private host volume")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG))
    args = parser.parse_args()
    print(json.dumps(bootstrap(args.database, args.config), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

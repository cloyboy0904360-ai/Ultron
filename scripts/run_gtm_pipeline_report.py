"""Generate the AIRWISE UK GTM pipeline report from the repository record store."""
from __future__ import annotations

import argparse
from pathlib import Path

from ultron.gtm_pipeline import load_records, render_pipeline_report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--store", default="data/gtm_records.json")
    parser.add_argument("--output", default="reports/gtm-pipeline.md")
    args = parser.parse_args()

    records = load_records(args.store)
    report = render_pipeline_report(records)
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(report, encoding="utf-8")
    print(f"Report written: {destination} ({len(records)} records)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

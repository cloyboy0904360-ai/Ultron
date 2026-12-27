"""Run one public-source opportunity intake pass and emit an audit report."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ultron.execution import ExecutionLedger
from ultron.opportunity_intake import discover_and_allocate, list_opportunities


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", default="data/ultron.sqlite3")
    parser.add_argument("--opportunities", default="data/opportunities.sqlite3")
    parser.add_argument("--output", default="reports/opportunity-intake.md")
    args = parser.parse_args()

    result = discover_and_allocate(
        ExecutionLedger(args.ledger),
        args.opportunities,
    )
    rows = list_opportunities(args.opportunities)
    lines = [
        "# ULTRON Opportunity Intake",
        "",
        f"- Observed at: {result['observed_at']}",
        f"- Sources checked: {result['sources_checked']}",
        f"- Signals seen: {result['signals_seen']}",
        f"- New opportunities: {result['new_opportunities']}",
        f"- Duplicates ignored: {result['duplicates']}",
        f"- Internal research pipelines allocated/recovered: {result['allocated']}",
        f"- Total stored: {result['stored_opportunities']}",
        "",
        (
            "This run uses public-source evidence and deterministic rules only. "
            "It does not contact prospects, submit applications, publish, spend money "
            "or establish customer demand or revenue."
        ),
        "",
        "## Source errors",
        "",
    ]
    if result["source_errors"]:
        lines.extend(f"- **{name}:** {error}" for name, error in result["source_errors"].items())
    else:
        lines.append("None.")
    lines.extend(["", "## Stored opportunities", ""])
    for item in rows:
        lines.extend([
            f"### {item['title']}",
            f"- Stream: {item['owner_stream']}",
            f"- Eligibility: {item['eligibility']}",
            f"- Score: {item['score']}/100",
            f"- Confidence heuristic: {item['confidence']}",
            f"- Estimated review effort: {item['estimated_effort']} hours",
            f"- Source: {item['source_url']}",
            f"- Pipeline ID: {item['allocated_pipeline_id'] or 'not allocated'}",
            f"- Risk: {item['risk']}",
            "",
        ])
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(result, sort_keys=True))
    if result["source_errors"] and not result["signals_seen"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

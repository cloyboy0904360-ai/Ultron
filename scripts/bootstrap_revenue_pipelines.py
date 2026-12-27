"""CLI wrapper for seeding ULTRON's five approved income-stream pipelines."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ultron.pipeline_bootstrap import DEFAULT_CONFIG, bootstrap


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database",
        required=True,
        help="path on a persistent private host volume",
    )
    parser.add_argument("--config", default=str(DEFAULT_CONFIG))
    args = parser.parse_args()
    print(json.dumps(bootstrap(args.database, args.config), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

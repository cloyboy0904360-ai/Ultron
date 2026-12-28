from pathlib import Path

REQUIRED_PATHS = [
    "AGENTS.md",
    ".github/copilot-instructions.md",
    "docs/GLOBAL_AGENT_OPERATING_STANDARD.md",
    "ultron/core_protocol.py",
    "SECURITY.md",
    "docs/ARCHITECTURE.md",
    "docs/MASTER_AUDIT.md",
    "docs/EXECUTION_STATUS.md",
    "docs/MASTER_CONTROL_DASHBOARD.md",
    "docs/ASSET_AUDIT.md",
    "docs/TASK_REGISTER.md",
    "docs/AGENT_NETWORK.md",
]


def main() -> None:
    root = Path(__file__).resolve().parents[1]

    missing = [p for p in REQUIRED_PATHS if not (root / p).exists()]
    if missing:
        raise SystemExit(f"Missing required files: {', '.join(missing)}")

    readme = (root / "README.md").read_text(encoding="utf-8").lower()
    if "type `18`" in readme or "authorize chatgpt" in readme:
        raise SystemExit("README contains invalid authorization instructions.")

    protocol = (root / "docs/GLOBAL_AGENT_OPERATING_STANDARD.md").read_text(encoding="utf-8")
    if "**Protocol version:** `1.1.0`" not in protocol:
        raise SystemExit("Unsupported or missing ULTRON core protocol version.")

    agents = (root / "AGENTS.md").read_text(encoding="utf-8")
    if "docs/GLOBAL_AGENT_OPERATING_STANDARD.md" not in agents:
        raise SystemExit("AGENTS.md must point to the canonical core protocol.")

    runtime = (root / "ultron/worker.py").read_text(encoding="utf-8")
    if "load_core_protocol" not in runtime:
        raise SystemExit("The shared worker must load the canonical core protocol.")

    discovery = (root / "ultron/employment/discovery.py").read_text(encoding="utf-8")
    if "load_core_protocol" not in discovery:
        raise SystemExit("The NOVA discovery workflow must load the canonical core protocol.")

    print("Repository validation checks passed.")


if __name__ == "__main__":
    main()

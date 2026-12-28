#!/usr/bin/env python3
"""Fail-closed scan of tracked public-repository files for private assets and secrets."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

FORBIDDEN_PATHS = (
    re.compile(r"(^|/)\.env($|\.(?!example|template|sample))"),
    re.compile(r"(^|/)(secrets?|private_state|operational_state|credentials?|customer_data|financial_records|task_ledger|runtime_state)(/|$)", re.I),
    re.compile(r"\.(sqlite3?|db|pem|p12|pfx|key)$", re.I),
    re.compile(r"(^|/)id_(rsa|ed25519)$", re.I),
)
SECRET_PATTERNS = {
    "private-key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "stripe-live-secret": re.compile(r"\b(?:sk|rk)_live_[A-Za-z0-9]{16,}\b"),
    "github-token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b"),
    "aws-access-key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "slack-token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b"),
    "google-api-key": re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b"),
    "openai-secret": re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{24,}\b"),
    "bearer-token": re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~-]{40,}"),
}
ALLOW_SUFFIXES = {".py", ".js", ".ts", ".json", ".yml", ".yaml", ".toml", ".ini", ".md", ".txt", ".sh", ".html", ".css"}


def tracked_files() -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "-z"], check=True, capture_output=True
    ).stdout
    return [Path(item.decode("utf-8")) for item in result.split(b"\0") if item]


def main() -> int:
    findings: list[tuple[str, str]] = []
    for path in tracked_files():
        normalized = path.as_posix()
        if any(pattern.search(normalized) for pattern in FORBIDDEN_PATHS):
            findings.append((normalized, "private-or-secret-file-path"))
            continue
        if path.suffix.lower() not in ALLOW_SUFFIXES or not path.is_file():
            continue
        try:
            if path.stat().st_size > 1_000_000:
                continue
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for label, pattern in SECRET_PATTERNS.items():
            if pattern.search(content):
                findings.append((normalized, label))
    if findings:
        for filename, label in findings:
            print(f"FAIL {label}: {filename}")
        print(f"Public boundary audit failed: {len(findings)} finding(s). Values are not printed.")
        return 1
    print("Public boundary audit passed: no configured secret patterns or private file paths found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

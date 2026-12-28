#!/usr/bin/env python3
"""Scan every reachable Git history blob for configured secrets and private paths."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import PurePosixPath

PATH_RULES = [
    re.compile(r"(^|/)\.env($|\.(?!example|template|sample))", re.I),
    re.compile(r"(^|/)(secrets?|private_state|operational_state|private_keys?)(/|$)", re.I),
    re.compile(r"\.(sqlite3?|db|pem|p12|pfx|key)$", re.I),
    re.compile(r"(^|/)id_(rsa|ed25519)$", re.I),
]
VALUE_RULES = {
    "private-key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "stripe-live-key": re.compile(r"\b(?:sk|rk)_live_[A-Za-z0-9]{16,}\b"),
    "github-token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b"),
    "aws-key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "slack-token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b"),
    "google-api-key": re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b"),
    "openai-secret": re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{24,}\b"),
    "generic-bearer": re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~-]{40,}"),
}
TEXT_SUFFIXES = {
    ".py", ".js", ".ts", ".json", ".yml", ".yaml", ".toml", ".ini",
    ".md", ".txt", ".sh", ".html", ".css", ".xml", ".cfg", ".conf",
}


def reachable_blobs() -> list[tuple[str, str]]:
    raw = subprocess.run(
        ["git", "rev-list", "--objects", "--all"],
        check=True, capture_output=True,
    ).stdout
    found: dict[str, str] = {}
    for line in raw.splitlines():
        parts = line.decode("utf-8", "replace").split(" ", 1)
        if len(parts) == 2:
            found[parts[0]] = parts[1]
    return list(found.items())


def main() -> int:
    objects = reachable_blobs()
    proc = subprocess.Popen(
        ["git", "cat-file", "--batch"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    assert proc.stdin is not None and proc.stdout is not None
    findings: set[tuple[str, str, str]] = set()
    scanned = 0
    for oid, raw_path in objects:
        path = raw_path.decode("utf-8", "replace")
        if any(rule.search(path) for rule in PATH_RULES):
            findings.add((oid[:12], path, "sensitive-historical-path"))
        suffix = PurePosixPath(path).suffix.lower()
        proc.stdin.write((oid + "\n").encode("ascii"))
        proc.stdin.flush()
        header = proc.stdout.readline().decode("ascii", "replace").strip().split()
        if len(header) != 3 or header[1] != "blob":
            continue
        size = int(header[2])
        if size > 1_000_000:
            remaining = size
            while remaining:
                chunk = proc.stdout.read(min(65536, remaining))
                if not chunk:
                    raise RuntimeError("Unexpected end of git cat-file stream")
                remaining -= len(chunk)
            proc.stdout.read(1)
            continue
        data = proc.stdout.read(size)
        proc.stdout.read(1)
        if suffix not in TEXT_SUFFIXES or b"\x00" in data:
            continue
        text = data.decode("utf-8", "replace")
        scanned += 1
        for label, pattern in VALUE_RULES.items():
            if pattern.search(text):
                findings.add((oid[:12], path, label))
    proc.stdin.close()
    return_code = proc.wait()
    if return_code:
        raise RuntimeError("git cat-file failed while reading reachable history")
    if findings:
        for oid, path, label in sorted(findings):
            print(f"FAIL {label}: commit-object={oid} path={path}")
        print(f"History scan failed: {len(findings)} finding(s); credential values suppressed.")
        return 1
    print(f"History scan passed: inspected {scanned} text blobs from {len(objects)} reachable objects.")
    print("Scope: all reachable refs/commits in this checkout; unreachable server-side objects and forks are excluded.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"History scan could not complete: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(2)

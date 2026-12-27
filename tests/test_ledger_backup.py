from __future__ import annotations

import os
import sqlite3
import stat

import pytest

from ultron.execution import ExecutionLedger
from ultron.ledger_backup import backup_ledger, restore_ledger


def test_backup_and_restore_preserve_ledger_state_and_private_modes(tmp_path):
    if os.name != "posix":
        pytest.skip("POSIX permission semantics required")
    source_dir = tmp_path / "source"
    backup_dir = tmp_path / "backups"
    restore_dir = tmp_path / "restore"
    for directory in (source_dir, backup_dir, restore_dir):
        directory.mkdir(mode=0o700)

    source = source_dir / "ledger.sqlite3"
    ledger = ExecutionLedger(source)
    task = ledger.submit("nova", "Research a bounded opportunity")
    claimed = ledger.claim(task.task_id, "REVENUE")
    ledger.record_output(
        task.task_id,
        "REVENUE",
        {"summary": "Candidate prepared"},
        lease_token=claimed.lease_token,
    )

    backup = backup_ledger(source, backup_dir / "backup.sqlite3")
    restored = restore_ledger(backup, restore_dir / "restored.sqlite3")
    restored_ledger = ExecutionLedger(restored)
    restored_task = restored_ledger.get(task.task_id)

    assert restored_task.status == "NOT_VERIFIED"
    assert restored_task.output == {"summary": "Candidate prepared"}
    assert stat.S_IMODE(backup.stat().st_mode) == 0o600
    assert stat.S_IMODE(restored.stat().st_mode) == 0o600
    with sqlite3.connect(restored) as connection:
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert connection.execute("SELECT COUNT(*) FROM task_events").fetchone()[0] >= 3


def test_backup_refuses_to_overwrite_existing_destination(tmp_path):
    source_dir = tmp_path / "source"
    backup_dir = tmp_path / "backups"
    source_dir.mkdir(mode=0o700)
    backup_dir.mkdir(mode=0o700)
    source = source_dir / "ledger.sqlite3"
    ExecutionLedger(source)
    destination = backup_dir / "backup.sqlite3"

    backup_ledger(source, destination)
    with pytest.raises(FileExistsError):
        backup_ledger(source, destination)


def test_restore_rejects_corrupt_backup_and_does_not_publish_partial_file(tmp_path):
    if os.name != "posix":
        pytest.skip("POSIX permission semantics required")
    backup_dir = tmp_path / "backups"
    restore_dir = tmp_path / "restore"
    backup_dir.mkdir(mode=0o700)
    restore_dir.mkdir(mode=0o700)
    corrupt = backup_dir / "corrupt.sqlite3"
    corrupt.write_bytes(b"not a sqlite database")
    corrupt.chmod(0o600)
    destination = restore_dir / "restored.sqlite3"

    with pytest.raises(sqlite3.DatabaseError):
        restore_ledger(corrupt, destination)

    assert not destination.exists()
    assert list(restore_dir.iterdir()) == []


def test_backup_rejects_group_or_world_accessible_destination_directory(tmp_path):
    if os.name != "posix":
        pytest.skip("POSIX permission semantics required")
    source_dir = tmp_path / "source"
    public_dir = tmp_path / "public"
    source_dir.mkdir(mode=0o700)
    public_dir.mkdir(mode=0o755)
    public_dir.chmod(0o755)
    source = source_dir / "ledger.sqlite3"
    ExecutionLedger(source)

    with pytest.raises(PermissionError, match="must be private"):
        backup_ledger(source, public_dir / "backup.sqlite3")

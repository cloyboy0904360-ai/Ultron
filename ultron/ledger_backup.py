"""Consistent, integrity-checked backups and restores for the ULTRON SQLite ledger."""

from __future__ import annotations

import os
import sqlite3
import stat
import uuid
from pathlib import Path


def _prepare_private_parent(path: Path) -> None:
    parent = path.parent
    parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if os.name == "posix":
        if parent.is_symlink():
            raise PermissionError("ledger backup directory must not be a symlink")
        if stat.S_IMODE(parent.stat().st_mode) & 0o077:
            raise PermissionError("ledger backup directory must be private (0700)")


def _open_private_file(path: Path, *, create: bool) -> int:
    flags = os.O_RDWR if create else os.O_RDONLY
    if create:
        flags |= os.O_CREAT | os.O_EXCL
    if os.name == "posix" and hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor = os.open(path, flags, 0o600)
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise PermissionError("ledger backup must be a regular file")
        if os.name == "posix":
            mode = stat.S_IMODE(os.fstat(descriptor).st_mode)
            if create:
                os.fchmod(descriptor, 0o600)
            elif mode & 0o077:
                raise PermissionError("ledger source file must be private (0600)")
        return descriptor
    except Exception:
        os.close(descriptor)
        raise


def _check_integrity(connection: sqlite3.Connection) -> None:
    result = [row[0] for row in connection.execute("PRAGMA integrity_check")]
    if result != ["ok"]:
        raise sqlite3.DatabaseError("ledger snapshot failed SQLite integrity_check")
    foreign_key_errors = connection.execute("PRAGMA foreign_key_check").fetchall()
    if foreign_key_errors:
        raise sqlite3.DatabaseError("ledger snapshot failed foreign_key_check")


def _snapshot(source: str | Path, destination: str | Path) -> Path:
    source_path = Path(source)
    destination_path = Path(destination)
    if source_path.resolve() == destination_path.resolve():
        raise ValueError("ledger source and destination must be different files")
    if source_path.is_symlink() or not source_path.is_file():
        raise PermissionError("ledger source must be an existing regular file")
    if destination_path.exists() or destination_path.is_symlink():
        raise FileExistsError(destination_path)

    _prepare_private_parent(source_path)
    _prepare_private_parent(destination_path)
    source_descriptor = _open_private_file(source_path, create=False)
    os.close(source_descriptor)

    temporary_path = destination_path.parent / (
        f".{destination_path.name}.{uuid.uuid4().hex}.tmp"
    )
    temporary_descriptor = _open_private_file(temporary_path, create=True)
    os.close(temporary_descriptor)

    source_connection = None
    destination_connection = None
    try:
        source_connection = sqlite3.connect(source_path, timeout=30)
        destination_connection = sqlite3.connect(temporary_path, timeout=30)
        source_connection.backup(destination_connection)
        _check_integrity(destination_connection)
        destination_connection.commit()
        destination_connection.close()
        destination_connection = None
        source_connection.close()
        source_connection = None

        if os.name == "posix":
            os.chmod(temporary_path, 0o600)
        # A hard link publishes the fully-written snapshot without overwriting
        # an existing destination if another process wins the race.
        os.link(temporary_path, destination_path)
        temporary_path.unlink()
        return destination_path
    finally:
        if destination_connection is not None:
            destination_connection.close()
        if source_connection is not None:
            source_connection.close()
        temporary_path.unlink(missing_ok=True)


def backup_ledger(source: str | Path, destination: str | Path) -> Path:
    """Create a consistent SQLite online backup without overwriting a prior backup."""
    return _snapshot(source, destination)


def restore_ledger(backup: str | Path, destination: str | Path) -> Path:
    """Restore a verified backup into a new private ledger database."""
    return _snapshot(backup, destination)

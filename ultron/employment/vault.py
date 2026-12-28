"""Encrypted, fail-closed storage for private employment application records.

Only ciphertext and opaque record identifiers are persisted. The encryption key
must be injected from an external secret manager; it is never generated,
persisted, logged or written to repository files by this module.
"""
from __future__ import annotations

import base64
import json
import os
import sqlite3
import stat
import uuid
from contextlib import closing
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_KEY_ENV = "ULTRON_EMPLOYMENT_VAULT_KEY"
_KEY_BYTES = 32
_NONCE_BYTES = 12
_AAD_PREFIX = b"ultron-employment-vault:v1:"
_MAX_RECORD_BYTES = 1_000_000


class VaultConfigurationError(RuntimeError):
    """Raised when secure vault configuration is missing or unsafe."""


class VaultIntegrityError(RuntimeError):
    """Raised when an encrypted application record cannot be authenticated."""


class EncryptedApplicationVault:
    """Small encrypted SQLite vault; not a substitute for a persistent host."""

    def __init__(self, database: str | Path, *, key: bytes):
        if not isinstance(key, bytes) or len(key) != _KEY_BYTES:
            raise VaultConfigurationError("vault encryption key must be exactly 32 bytes")
        self.database = Path(database)
        self._key = key
        self._prepare_private_database()
        with closing(self._connect()) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS applications (
                    record_id TEXT PRIMARY KEY,
                    nonce BLOB NOT NULL,
                    ciphertext BLOB NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.commit()

    @classmethod
    def from_environment(cls, database: str | Path) -> "EncryptedApplicationVault":
        """Load a base64-encoded 32-byte key from the host's secret injection."""
        encoded = os.environ.get(_KEY_ENV)
        if not encoded:
            raise VaultConfigurationError(f"{_KEY_ENV} is not configured")
        try:
            key = base64.b64decode(encoded, validate=True)
        except (ValueError, base64.binascii.Error) as exc:
            raise VaultConfigurationError(f"{_KEY_ENV} must be valid base64") from exc
        if len(key) != _KEY_BYTES:
            raise VaultConfigurationError(f"{_KEY_ENV} must decode to exactly 32 bytes")
        return cls(database, key=key)

    def _prepare_private_database(self) -> None:
        parent = self.database.parent
        parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if os.name != "posix":
            return
        if parent.is_symlink():
            raise PermissionError("vault parent directory must not be a symlink")
        if stat.S_IMODE(parent.stat().st_mode) & 0o077:
            raise PermissionError("vault parent directory must be private (0700)")
        if self.database.is_symlink():
            raise PermissionError("vault database must not be a symlink")
        if self.database.exists():
            if not self.database.is_file():
                raise PermissionError("vault database must be a regular file")
            if stat.S_IMODE(self.database.stat().st_mode) & 0o077:
                raise PermissionError("vault database file must be private (0600)")
            return
        flags = os.O_CREAT | os.O_EXCL | os.O_RDWR
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        descriptor = os.open(self.database, flags, 0o600)
        try:
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                raise PermissionError("vault database must be a regular file")
            os.fchmod(descriptor, 0o600)
        finally:
            os.close(descriptor)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database, timeout=10)
        connection.execute("PRAGMA secure_delete = ON")
        return connection

    @staticmethod
    def _associated_data(record_id: str) -> bytes:
        return _AAD_PREFIX + record_id.encode("ascii")

    def store(self, record: dict[str, Any]) -> str:
        """Encrypt and store one JSON-compatible private application object."""
        if not isinstance(record, dict):
            raise TypeError("application record must be an object")
        try:
            plaintext = json.dumps(
                record, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise ValueError("application record must contain JSON-compatible values") from exc
        if len(plaintext) > _MAX_RECORD_BYTES:
            raise ValueError("application record exceeds the 1 MB limit")

        record_id = str(uuid.uuid4())
        nonce = os.urandom(_NONCE_BYTES)
        ciphertext = AESGCM(self._key).encrypt(
            nonce, plaintext, self._associated_data(record_id)
        )
        with closing(self._connect()) as connection:
            connection.execute(
                "INSERT INTO applications(record_id, nonce, ciphertext, created_at) "
                "VALUES (?, ?, ?, datetime('now'))",
                (record_id, nonce, ciphertext),
            )
            connection.commit()
        return record_id

    def load(self, record_id: str) -> dict[str, Any] | None:
        """Authenticate and decrypt one record; never return partial plaintext."""
        if not isinstance(record_id, str) or not record_id:
            raise ValueError("record_id must be a non-empty string")
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT nonce, ciphertext FROM applications WHERE record_id = ?",
                (record_id,),
            ).fetchone()
        if row is None:
            return None
        try:
            plaintext = AESGCM(self._key).decrypt(
                bytes(row[0]), bytes(row[1]), self._associated_data(record_id)
            )
            record = json.loads(plaintext.decode("utf-8"))
        except (InvalidTag, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise VaultIntegrityError("application record authentication failed") from exc
        if not isinstance(record, dict):
            raise VaultIntegrityError("application record payload is not an object")
        return record

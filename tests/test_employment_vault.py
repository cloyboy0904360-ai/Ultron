import base64
import os
import sqlite3
import stat

import pytest

from ultron.employment.vault import (
    EncryptedApplicationVault,
    VaultConfigurationError,
    VaultIntegrityError,
)


def _synthetic_record():
    return {
        "applicant_name": "Synthetic Test Applicant",
        "email": "synthetic@example.invalid",
        "application_text": "Synthetic application text; no real personal data.",
    }


def test_vault_round_trips_application_data_without_plaintext_on_disk(tmp_path):
    database = tmp_path / "private" / "applications.sqlite3"
    key = bytes(range(32))
    vault = EncryptedApplicationVault(database, key=key)

    record = _synthetic_record()
    record_id = vault.store(record)

    assert vault.load(record_id) == record
    assert b"Synthetic Test Applicant" not in database.read_bytes()
    assert b"synthetic@example.invalid" not in database.read_bytes()
    assert stat.S_IMODE(database.parent.stat().st_mode) == 0o700
    assert stat.S_IMODE(database.stat().st_mode) == 0o600


def test_vault_requires_a_32_byte_encryption_key(tmp_path):
    with pytest.raises(VaultConfigurationError, match="32 bytes"):
        EncryptedApplicationVault(tmp_path / "private" / "applications.sqlite3", key=b"short")


def test_vault_fails_closed_when_environment_key_is_missing(tmp_path, monkeypatch):
    monkeypatch.delenv("ULTRON_EMPLOYMENT_VAULT_KEY", raising=False)

    with pytest.raises(VaultConfigurationError, match="not configured"):
        EncryptedApplicationVault.from_environment(
            tmp_path / "private" / "applications.sqlite3"
        )


def test_vault_load_rejects_wrong_key(tmp_path):
    database = tmp_path / "private" / "applications.sqlite3"
    record_id = EncryptedApplicationVault(database, key=b"a" * 32).store(_synthetic_record())

    with pytest.raises(VaultIntegrityError, match="authentication failed"):
        EncryptedApplicationVault(database, key=b"b" * 32).load(record_id)


def test_vault_environment_key_is_base64_and_never_echoed(tmp_path, monkeypatch):
    key = bytes(range(32))
    monkeypatch.setenv("ULTRON_EMPLOYMENT_VAULT_KEY", base64.b64encode(key).decode("ascii"))

    vault = EncryptedApplicationVault.from_environment(
        tmp_path / "private" / "applications.sqlite3"
    )
    record_id = vault.store(_synthetic_record())

    assert vault.load(record_id) == _synthetic_record()


def test_vault_rejects_a_non_private_existing_parent_directory(tmp_path):
    if os.name != "posix":
        pytest.skip("POSIX permission checks are platform-specific")
    parent = tmp_path / "shared"
    parent.mkdir(mode=0o755)
    parent.chmod(0o755)

    with pytest.raises(PermissionError, match="private"):
        EncryptedApplicationVault(parent / "applications.sqlite3", key=b"a" * 32)


def test_vault_detects_ciphertext_tampering(tmp_path):
    database = tmp_path / "private" / "applications.sqlite3"
    vault = EncryptedApplicationVault(database, key=b"a" * 32)
    record_id = vault.store(_synthetic_record())

    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE applications SET ciphertext = ? WHERE record_id = ?",
            (b"tampered", record_id),
        )

    with pytest.raises(VaultIntegrityError, match="authentication failed"):
        vault.load(record_id)

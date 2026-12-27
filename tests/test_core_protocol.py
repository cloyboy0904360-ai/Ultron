from pathlib import Path

import pytest

from ultron import core_protocol


def test_load_core_protocol_returns_versioned_canonical_policy():
    content = core_protocol.load_core_protocol()

    assert "**Protocol version:** `1.1.0`" in content
    assert "ONE REVENUE OPPORTUNITY" in content
    assert "INSPECT → IDENTIFY FLAWS → REPRODUCE → FIX → TEST → VERIFY" in content


def test_load_core_protocol_fails_closed_when_file_is_missing(monkeypatch):
    monkeypatch.setattr(
        core_protocol, "CORE_PROTOCOL_PATH", Path("/missing/ultron-core-protocol.md")
    )

    with pytest.raises(RuntimeError, match="unavailable"):
        core_protocol.load_core_protocol()


def test_load_core_protocol_fails_closed_on_unsupported_version(tmp_path, monkeypatch):
    protocol = tmp_path / "protocol.md"
    protocol.write_text(
        "**Protocol version:** `9.9.9`\n"
        "ULTRON CORE\nONE REVENUE OPPORTUNITY\n"
        "INSPECT → IDENTIFY FLAWS → REPRODUCE → FIX → TEST → VERIFY\n£0 upfront",
        encoding="utf-8",
    )
    monkeypatch.setattr(core_protocol, "CORE_PROTOCOL_PATH", protocol)

    with pytest.raises(RuntimeError, match="unsupported"):
        core_protocol.load_core_protocol()

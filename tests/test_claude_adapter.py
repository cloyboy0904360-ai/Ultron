import sys
from types import ModuleType

import pytest

from ultron.claude_adapter import create_claude_options


def test_claude_adapter_uses_user_project_sources_exact_skill_and_safe_tools(monkeypatch):
    captured = {}

    class FakeOptions:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    fake_sdk = ModuleType("claude_agent_sdk")
    fake_sdk.ClaudeAgentOptions = FakeOptions
    monkeypatch.setitem(sys.modules, "claude_agent_sdk", fake_sdk)

    options = create_claude_options("nova", ".", ["ultron-nova", "create-plan"])

    assert isinstance(options, FakeOptions)
    assert captured["setting_sources"] == ["user", "project"]
    assert captured["skills"] == ["ultron-nova", "create-plan"]
    assert captured["allowed_tools"] == ["Read", "Grep", "Glob"]


def test_claude_adapter_rejects_missing_skill_before_sdk_import():
    with pytest.raises(ValueError, match="unknown skill"):
        create_claude_options("nova", ".", [])

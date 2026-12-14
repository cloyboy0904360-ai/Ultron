from pathlib import Path

import pytest

from ultron.agent_registry import AGENTS
from ultron.skills import discover_project_skills, validate_skill_selection


def test_exact_skill_names_are_accepted():
    assert validate_skill_selection(["create-plan", "gh-address-comments"], ["create-plan"]) == [
        "create-plan"
    ]


def test_all_selects_every_discovered_skill():
    assert validate_skill_selection(["alpha", "beta"], "all") == ["alpha", "beta"]


def test_wildcard_suffix_is_rejected():
    with pytest.raises(ValueError, match="exact skill names"):
        validate_skill_selection(["docs:read"], ["docs:*"])


def test_unknown_exact_skill_is_rejected():
    with pytest.raises(ValueError, match="unknown skill"):
        validate_skill_selection(["create-plan"], ["missing"])


def test_duplicate_skill_selection_is_rejected():
    with pytest.raises(ValueError, match="duplicate"):
        validate_skill_selection(["create-plan"], ["create-plan", "create-plan"])


def test_discovers_all_project_skills_separately_for_claude_and_codex(tmp_path):
    for provider, folder in [("claude", ".claude/skills"), ("codex", ".agents/skills")]:
        skill = tmp_path / folder / "ultron-nova"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            "---\\nname: ultron-nova\\ndescription: test\\n---\\n",
            encoding="utf-8",
        )
        assert discover_project_skills(tmp_path, provider) == ["ultron-nova"]


def test_repository_contains_a_skill_for_every_agent():
    root = Path(__file__).resolve().parents[1]
    expected = {f"ultron-{agent_id}" for agent_id in AGENTS}
    assert set(discover_project_skills(root, "claude")) == expected
    assert set(discover_project_skills(root, "codex")) == expected            (skill / "SKILL.md").write_text(
                "\\n".join(["---", "name: ultron-nova", "description: test", "---", ""]),
                encoding="utf-8",
            ) import Path

import pytest

from ultron.agent_registry import AGENTS
from ultron.skills import discover_project_skills, validate_skill_selection


def test_exact_skill_names_are_accepted():
    assert validate_skill_selection(["create-plan", "gh-address-comments"], ["create-plan"]) == [
        "create-plan"
    ]


def test_all_selects_every_discovered_skill():
    assert validate_skill_selection(["alpha", "beta"], "all") == ["alpha", "beta"]


def test_wildcard_suffix_is_rejected():
    with pytest.raises(ValueError, match="exact skill names"):
        validate_skill_selection(["docs:read"], ["docs:*"])


def test_unknown_exact_skill_is_rejected():
    with pytest.raises(ValueError, match="unknown skill"):
        validate_skill_selection(["create-plan"], ["missing"])


def test_duplicate_skill_selection_is_rejected():
    with pytest.raises(ValueError, match="duplicate"):
        validate_skill_selection(["create-plan"], ["create-plan", "create-plan"])


def test_discovers_all_project_skills_separately_for_claude_and_codex(tmp_path):
    for provider, folder in [("claude", ".claude/skills"), ("codex", ".agents/skills")]:
        skill = tmp_path / folder / "ultron-nova"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            "---\\nname: ultron-nova\\ndescription: test\\n---\\n",
            encoding="utf-8",
        )
        assert discover_project_skills(tmp_path, provider) == ["ultron-nova"]


def test_repository_contains_a_skill_for_every_agent():
    root = Path(__file__).resolve().parents[1]
    expected = {f"ultron-{agent_id}" for agent_id in AGENTS}
    assert set(discover_project_skills(root, "claude")) == expected
    assert set(discover_project_skills(root, "codex")) == expected

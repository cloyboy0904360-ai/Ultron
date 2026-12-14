import pytest

from ultron.skills import validate_skill_selection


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

import json

import pytest

from ultron.departments import load_department, load_department_registry


def test_department_registry_has_fourteen_unique_departments():
    registry = load_department_registry()
    departments = registry["departments"]
    assert len(departments) == 14
    assert len({item["id"] for item in departments}) == 14


def test_every_department_maps_to_existing_runtime_and_profile():
    registry = load_department_registry()
    owners = set(registry["core_runtime_agents"])
    for department in registry["departments"]:
        assert department["runtime_owner"] in owners
        assert department["profile_id"]


def test_department_loader_returns_expected_department():
    department = load_department("auditor")
    assert department["name"] == "AUDITOR"
    assert "approve_own_work" in department["prohibited_actions"]


def test_unknown_department_is_rejected():
    with pytest.raises(ValueError, match="unknown ULTRON department"):
        load_department("not-a-real-department")


def test_registry_fails_if_ai_is_not_disabled_by_default(monkeypatch, tmp_path):
    import ultron.departments as module

    registry = json.loads(module.REGISTRY_PATH.read_text(encoding="utf-8"))
    registry["shared_controls"]["ai_disabled_by_default"] = False
    registry_path = tmp_path / "department_registry.json"
    registry_path.write_text(json.dumps(registry), encoding="utf-8")
    monkeypatch.setattr(module, "REGISTRY_PATH", registry_path)

    with pytest.raises(ValueError, match="AI must remain disabled"):
        module.load_department_registry()


def test_registry_fails_on_duplicate_department_ids(monkeypatch, tmp_path):
    import ultron.departments as module

    registry = json.loads(module.REGISTRY_PATH.read_text(encoding="utf-8"))
    registry["departments"].append(registry["departments"][0])
    registry_path = tmp_path / "department_registry.json"
    registry_path.write_text(json.dumps(registry), encoding="utf-8")
    monkeypatch.setattr(module, "REGISTRY_PATH", registry_path)

    with pytest.raises(ValueError, match="exactly fourteen"):
        module.load_department_registry()

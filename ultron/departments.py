"""Validated registry for ULTRON's fourteen specialist departments.

Departments are ownership and capability definitions mapped onto the existing
four bounded runtime workers. They are not fourteen live model processes.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "config" / "agents" / "department_registry.json"
PROFILE_PATH = ROOT / "config" / "agents" / "profiles.json"
EXPECTED_RUNTIME_AGENTS = {"REVENUE", "COMMERCE", "OPERATIONS", "FINANCE_CONTROL"}


def load_department_registry() -> dict[str, Any]:
    """Load and validate the department registry against current runtime profiles."""
    try:
        registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        profiles = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise RuntimeError("department registry or specialist profile file is unavailable or invalid") from None

    if not isinstance(registry, dict) or registry.get("schema_version") != 1:
        raise ValueError("unsupported department registry schema")
    runtime_map = registry.get("core_runtime_agents")
    departments = registry.get("departments")
    if not isinstance(runtime_map, dict) or set(runtime_map) != EXPECTED_RUNTIME_AGENTS:
        raise ValueError("department registry must map the four existing core runtime agents")
    if not isinstance(departments, list) or len(departments) != 14:
        raise ValueError("department registry must contain exactly fourteen departments")

    available_profiles = {
        item.get("id") for item in profiles.get("profiles", [])
        if isinstance(item, dict)
    }
    seen: set[str] = set()
    for item in departments:
        if not isinstance(item, dict):
            raise ValueError("each department must be an object")
        department_id = item.get("id")
        if not isinstance(department_id, str) or not department_id or department_id in seen:
            raise ValueError("department ids must be unique non-empty strings")
        seen.add(department_id)
        if item.get("runtime_owner") not in EXPECTED_RUNTIME_AGENTS:
            raise ValueError(f"department {department_id!r} has an unknown runtime owner")
        if item.get("profile_id") not in available_profiles:
            raise ValueError(f"department {department_id!r} references an unknown specialist profile")
        for field in ("name", "department", "mandate", "capabilities", "permissions",
                      "prohibited_actions", "acceptance_evidence"):
            if field not in item or not item[field]:
                raise ValueError(f"department {department_id!r} is missing {field}")
        if not isinstance(item["capabilities"], list) or not isinstance(item["permissions"], list):
            raise ValueError(f"department {department_id!r} capabilities and permissions must be lists")
        if not isinstance(item["prohibited_actions"], list) or not isinstance(item["acceptance_evidence"], list):
            raise ValueError(f"department {department_id!r} controls and evidence must be lists")

    if set(runtime_map) != EXPECTED_RUNTIME_AGENTS:
        raise ValueError("core runtime agent map is incomplete")
    for runtime_agent, profile_ids in runtime_map.items():
        if not isinstance(profile_ids, list) or not profile_ids:
            raise ValueError(f"{runtime_agent} must have at least one specialist profile")
        if any(profile_id not in available_profiles for profile_id in profile_ids):
            raise ValueError(f"{runtime_agent} references an unknown specialist profile")

    controls = registry.get("shared_controls", {})
    if controls.get("ai_disabled_by_default") is not True:
        raise ValueError("AI must remain disabled by default")
    if controls.get("zero_upfront") is not True or controls.get("no_self_approval") is not True:
        raise ValueError("zero-upfront and no-self-approval controls are mandatory")
    return registry


def load_department(department_id: str) -> dict[str, Any]:
    """Return one validated department by id."""
    if not isinstance(department_id, str) or not department_id.strip():
        raise ValueError("department id must be a non-empty string")
    registry = load_department_registry()
    for item in registry["departments"]:
        if item["id"] == department_id:
            return item
    raise ValueError("unknown ULTRON department")

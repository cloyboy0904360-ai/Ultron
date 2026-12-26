"""Independent department contracts and safe task-envelope preparation.

This module does not invoke models or external tools. It makes each registered
department addressable and validates work before a future executor is attached.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ultron.departments import load_department, load_department_registry

VALID_STATUSES = {
    "READY", "RUNNING", "VERIFIED", "BLOCKED",
    "AWAITING_APPROVAL", "FAILED", "NOT_VERIFIED",
}
FORBIDDEN_KEYS = {
    "password", "api_key", "access_token", "refresh_token",
    "payment_details", "recovery_answers", "private_key",
}


@dataclass(frozen=True)
class AgentContract:
    """A uniquely addressable department with a bounded mandate."""

    id: str
    name: str
    department: str
    runtime_owner: str
    profile_id: str
    mandate: str
    capabilities: tuple[str, ...]
    permissions: tuple[str, ...]
    prohibited_actions: tuple[str, ...]
    acceptance_evidence: tuple[str, ...]


@dataclass(frozen=True)
class AgentTask:
    """Validated task envelope; it is not an instruction to execute tools."""

    department_id: str
    objective: str
    inputs: dict[str, Any]
    required_evidence: tuple[str, ...]
    status: str
    approval_required: bool


def load_agent_contracts() -> dict[str, AgentContract]:
    """Load all fourteen unique department contracts from the canonical registry."""
    registry = load_department_registry()
    contracts: dict[str, AgentContract] = {}
    for item in registry["departments"]:
        contract = AgentContract(
            id=item["id"],
            name=item["name"],
            department=item["department"],
            runtime_owner=item["runtime_owner"],
            profile_id=item["profile_id"],
            mandate=item["mandate"],
            capabilities=tuple(item["capabilities"]),
            permissions=tuple(item["permissions"]),
            prohibited_actions=tuple(item["prohibited_actions"]),
            acceptance_evidence=tuple(item["acceptance_evidence"]),
        )
        if contract.id in contracts:
            raise ValueError(f"duplicate department contract: {contract.id}")
        contracts[contract.id] = contract
    if len(contracts) != 14:
        raise ValueError("exactly fourteen independent department contracts are required")
    return contracts


def get_agent_contract(department_id: str) -> AgentContract:
    """Resolve one department by its unique ID."""
    if not isinstance(department_id, str) or not department_id.strip():
        raise ValueError("department id must be a non-empty string")
    item = load_department(department_id.strip())
    return AgentContract(
        id=item["id"],
        name=item["name"],
        department=item["department"],
        runtime_owner=item["runtime_owner"],
        profile_id=item["profile_id"],
        mandate=item["mandate"],
        capabilities=tuple(item["capabilities"]),
        permissions=tuple(item["permissions"]),
        prohibited_actions=tuple(item["prohibited_actions"]),
        acceptance_evidence=tuple(item["acceptance_evidence"]),
    )


def _reject_secret_fields(value: Any, path: str = "inputs") -> None:
    if isinstance(value, dict):
        for key, nested in value.items():
            if not isinstance(key, str):
                raise TypeError(f"{path} keys must be strings")
            if key.lower() in FORBIDDEN_KEYS:
                raise ValueError(f"secret-like field is not permitted: {path}.{key}")
            _reject_secret_fields(nested, f"{path}.{key}")
    elif isinstance(value, list):
        for index, nested in enumerate(value):
            _reject_secret_fields(nested, f"{path}[{index}]")


def prepare_agent_task(
    department_id: str,
    objective: str,
    inputs: dict[str, Any] | None = None,
    required_evidence: list[str] | None = None,
    *,
    external_action: bool = False,
) -> AgentTask:
    """Validate and prepare a task envelope without executing it."""
    contract = get_agent_contract(department_id)
    if not isinstance(objective, str) or not objective.strip():
        raise ValueError("objective must be a non-empty string")
    if inputs is None:
        inputs = {}
    if not isinstance(inputs, dict):
        raise TypeError("inputs must be an object")
    if type(external_action) is not bool:
        raise TypeError("external_action must be an explicit boolean")
    _reject_secret_fields(inputs)
    evidence = required_evidence if required_evidence is not None else list(contract.acceptance_evidence)
    if not isinstance(evidence, list) or any(
        not isinstance(item, str) or not item.strip() for item in evidence
    ):
        raise ValueError("required_evidence must be a list of non-empty strings")
    return AgentTask(
        department_id=contract.id,
        objective=objective.strip(),
        inputs=inputs,
        required_evidence=tuple(evidence),
        status="AWAITING_APPROVAL" if external_action else "READY",
        approval_required=external_action,
    )

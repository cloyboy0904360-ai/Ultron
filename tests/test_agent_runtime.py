import pytest

from ultron.agent_runtime import (
    get_agent_contract,
    load_agent_contracts,
    prepare_agent_task,
)


def test_all_fourteen_departments_have_unique_addressable_contracts():
    contracts = load_agent_contracts()
    assert len(contracts) == 14
    assert len(set(contracts)) == 14
    assert contracts["nova"].name == "NOVA"
    assert contracts["publisher"].name == "PUBLISHER"


@pytest.mark.parametrize(
    "department_id",
    [
        "nova", "forge", "sales", "ops", "finance", "pixel", "sentinel",
        "auditor", "legal", "atlas", "support", "data", "scout", "publisher",
    ],
)
def test_each_department_resolves_to_a_bounded_contract(department_id):
    contract = get_agent_contract(department_id)
    assert contract.id == department_id
    assert contract.runtime_owner in {
        "REVENUE", "COMMERCE", "OPERATIONS", "FINANCE_CONTROL"
    }
    assert contract.capabilities
    assert contract.permissions
    assert contract.prohibited_actions
    assert contract.acceptance_evidence


def test_task_envelope_is_ready_but_does_not_execute():
    task = prepare_agent_task(
        "nova",
        "Find zero-upfront UK research opportunities",
        {"region": "UK"},
    )
    assert task.status == "READY"
    assert task.approval_required is False
    assert task.department_id == "nova"
    assert task.required_evidence


def test_external_action_task_is_held_for_approval():
    task = prepare_agent_task("publisher", "Publish approved content", external_action=True)
    assert task.status == "AWAITING_APPROVAL"
    assert task.approval_required is True


def test_secret_like_fields_are_rejected_recursively():
    with pytest.raises(ValueError, match="secret-like field"):
        prepare_agent_task("forge", "Inspect config", {"nested": {"api_key": "do-not-store"}})


def test_invalid_department_and_task_inputs_are_rejected():
    with pytest.raises(ValueError, match="unknown ULTRON department"):
        get_agent_contract("unknown")
    with pytest.raises(ValueError, match="objective"):
        prepare_agent_task("nova", " ")
    with pytest.raises(TypeError, match="inputs must be an object"):
        prepare_agent_task("nova", "Research", ["not", "an", "object"])

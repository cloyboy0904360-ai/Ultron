import copy
import json
import runpy
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
validate_registry = runpy.run_path(str(ROOT / "scripts" / "validate_ultron2_registry.py"))["validate_registry"]
REGISTRY_PATH = ROOT / "config" / "ultron2" / "operating_system.json"

REQUIRED_ROLES = {
    "pm",
    "nova",
    "sales",
    "finance",
    "ops",
    "forge",
    "guardian",
    "pixel_seo",
}

REQUIRED_INCOME_LANES = {
    "airwise_uk_shark_affiliate",
    "sme_digital_services",
    "business_turnaround_partnerships",
    "legitimate_digital_asset_recovery",
    "digital_products_content_licensing",
    "multi_channel_ecommerce",
}

REQUIRED_REGISTRIES = {
    "task",
    "agent",
    "income_opportunity",
    "revenue_ledger",
    "asset",
    "workflow",
    "trigger",
    "endpoint",
    "customer_delivery",
    "error_audit",
}


def load_registry() -> dict:
    assert REGISTRY_PATH.is_file(), (
        "ULTRON 2.0 persistent operating registry must exist at "
        "config/ultron2/operating_system.json"
    )
    return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))


def test_registry_defines_all_six_income_lanes_and_eight_roles() -> None:
    registry = load_registry()

    assert {item["id"] for item in registry["agent_registry"]} == REQUIRED_ROLES
    assert {item["id"] for item in registry["income_opportunity_registry"]} == REQUIRED_INCOME_LANES


def test_every_role_has_contracts_permissions_and_verification_state() -> None:
    registry = load_registry()

    for role in registry["agent_registry"]:
        assert role["core_worker"] in {"REVENUE", "COMMERCE", "OPERATIONS", "FINANCE_CONTROL"}
        assert role["input_contract"]
        assert role["output_contract"]
        assert role["permissions"]
        assert role["prohibited_actions"]
        assert role["verification"]["status"] in registry["allowed_statuses"]


def test_all_ten_business_registries_have_stable_ids_and_timestamps() -> None:
    registry = load_registry()

    assert set(registry["registries"]) == REQUIRED_REGISTRIES
    for name, record in registry["registries"].items():
        assert record["registry_id"], name
        assert record["updated_at"], name
        assert record["system_of_record"], name
        assert record["status"] in registry["allowed_statuses"], name


def test_revenue_is_recognised_only_from_cleared_receipts() -> None:
    registry = load_registry()

    policy = registry["financial_controls"]["revenue_recognition"]
    assert policy["requires_cleared_receipt"] is True
    assert policy["requires_provider_reference"] is True
    assert policy["excludes_projected_and_pending_amounts"] is True
    assert registry["financial_controls"]["verified_revenue_pence"] == 0


def test_zero_upfront_and_approval_gates_are_enforced_in_registry() -> None:
    registry = load_registry()

    controls = registry["financial_controls"]
    assert controls["zero_upfront_spend"] is True
    assert controls["personal_funds_allowed"] is False
    assert controls["borrowing_allowed"] is False
    assert "external_contact_outside_standing_authorisation" in controls["approval_required_actions"]
    assert "account_changes" in controls["approval_required_actions"]
    assert "production_deployment" in controls["approval_required_actions"]

def test_registry_validator_accepts_the_persisted_operating_system() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "validate_ultron2_registry.py")],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert "operating registry: valid" in result.stdout


def test_registry_validator_rejects_duplicate_agent_ids() -> None:
    registry = copy.deepcopy(load_registry())
    registry["agent_registry"].append(registry["agent_registry"][0])

    errors = validate_registry(registry, root=ROOT, check_files=False)

    assert "duplicate agent id" in errors


def test_registry_validator_rejects_unverified_revenue() -> None:
    registry = copy.deepcopy(load_registry())
    registry["income_opportunity_registry"][0]["verified_revenue_pence"] = 1

    errors = validate_registry(registry, root=ROOT, check_files=False)

    assert any("unverified lane cannot claim verified revenue" in error for error in errors)


def test_every_income_lane_has_the_complete_operational_register_contract() -> None:
    registry = load_registry()
    required_fields = {
        "project_owner",
        "assigned_agent",
        "supporting_agents",
        "current_task",
        "current_task_id",
        "task_status",
        "status_display",
        "last_successful_execution",
        "revenue_generated_pence",
        "revenue_received_pence",
        "costs_recorded_pence",
        "outstanding_approvals",
        "outstanding_user_actions",
        "next_action",
    }
    role_ids = {role["id"] for role in registry["agent_registry"]}

    for lane in registry["income_opportunity_registry"]:
        assert required_fields <= set(lane), lane["id"]
        assert lane["project_owner"]
        assert lane["assigned_agent"] in role_ids
        assert set(lane["supporting_agents"]) <= role_ids
        assert lane["task_status"] in registry["allowed_statuses"]
        assert lane["status_display"]
        assert lane["current_task"]
        assert lane["next_action"]
        assert lane["last_successful_execution"] is None or isinstance(
            lane["last_successful_execution"], str
        )
        for field in (
            "revenue_generated_pence",
            "revenue_received_pence",
            "costs_recorded_pence",
        ):
            assert type(lane[field]) is int and lane[field] >= 0
        assert isinstance(lane["outstanding_approvals"], list)
        assert isinstance(lane["outstanding_user_actions"], list)


def test_not_started_is_a_supported_operating_status() -> None:
    registry = load_registry()
    assert "NOT_STARTED" in registry["allowed_statuses"]

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "config" / "ultron2" / "operating_system.json"
ALLOWED_STATUSES = {
    "READY", "RUNNING", "VERIFIED", "BLOCKED",
    "AWAITING_APPROVAL", "FAILED", "NOT_VERIFIED",
}
REQUIRED_ROLES = {
    "pm", "nova", "sales", "finance", "ops", "forge", "guardian", "pixel_seo",
}
REQUIRED_LANES = {
    "airwise_uk_shark_affiliate",
    "sme_digital_services",
    "business_turnaround_partnerships",
    "legitimate_digital_asset_recovery",
    "digital_products_content_licensing",
    "multi_channel_ecommerce",
}
REQUIRED_REGISTRIES = {
    "task", "agent", "income_opportunity", "revenue_ledger", "asset",
    "workflow", "trigger", "endpoint", "customer_delivery", "error_audit",
}
SECRET_FIELD_NAMES = {
    "api_key", "access_token", "password", "secret", "token",
    "authorization", "webhook_url", "session_secret",
}


def _timestamp(value: Any) -> bool:
    if not isinstance(value, str) or not value:
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def _secret_keys(value: Any, path: str = "") -> list[str]:
    findings: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = str(key).lower()
            if normalized in SECRET_FIELD_NAMES:
                findings.append(f"{path}.{key}" if path else str(key))
            findings.extend(_secret_keys(child, f"{path}.{key}" if path else str(key)))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            findings.extend(_secret_keys(child, f"{path}[{index}]"))
    return findings


def validate_registry(
    registry: dict[str, Any],
    root: Path = ROOT,
    check_files: bool = True,
) -> list[str]:
    errors: list[str] = []
    if registry.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    if not _timestamp(registry.get("snapshot_at")):
        errors.append("snapshot_at must be an ISO-8601 timestamp")
    if set(registry.get("allowed_statuses", [])) != ALLOWED_STATUSES:
        errors.append("allowed_statuses does not match the approved status vocabulary")

    roles = registry.get("agent_registry", [])
    role_ids = [role.get("id") for role in roles if isinstance(role, dict)]
    if len(role_ids) != len(set(role_ids)):
        errors.append("duplicate agent id")
    if set(role_ids) != REQUIRED_ROLES:
        errors.append("agent_registry must contain exactly the eight required roles")
    for role in roles:
        if not isinstance(role, dict):
            errors.append("agent_registry entries must be objects")
            continue
        if role.get("core_worker") not in {"REVENUE", "COMMERCE", "OPERATIONS", "FINANCE_CONTROL"}:
            errors.append(f"{role.get('id')}: invalid core_worker")
        for field in ("input_contract", "output_contract", "permissions", "prohibited_actions"):
            if not role.get(field):
                errors.append(f"{role.get('id')}: missing {field}")
        verification = role.get("verification", {})
        if verification.get("status") not in ALLOWED_STATUSES:
            errors.append(f"{role.get('id')}: invalid verification status")

    lanes = registry.get("income_opportunity_registry", [])
    lane_ids = [lane.get("id") for lane in lanes if isinstance(lane, dict)]
    if len(lane_ids) != len(set(lane_ids)):
        errors.append("duplicate income lane id")
    if set(lane_ids) != REQUIRED_LANES:
        errors.append("income_opportunity_registry must contain exactly the six required lanes")
    for lane in lanes:
        if not isinstance(lane, dict):
            errors.append("income lane entries must be objects")
            continue
        if lane.get("status") not in ALLOWED_STATUSES:
            errors.append(f"{lane.get('id')}: invalid income lane status")
        amount = lane.get("verified_revenue_pence")
        if type(amount) is not int or amount < 0:
            errors.append(f"{lane.get('id')}: verified_revenue_pence must be non-negative integer pence")
        if lane.get("status") != "VERIFIED" and amount != 0:
            errors.append(f"{lane.get('id')}: unverified lane cannot claim verified revenue")

    registries = registry.get("registries", {})
    if set(registries) != REQUIRED_REGISTRIES:
        errors.append("registries must define all ten required business registries")
    registry_ids = []
    for name, record in registries.items():
        if not isinstance(record, dict):
            errors.append(f"{name}: registry record must be an object")
            continue
        registry_ids.append(record.get("registry_id"))
        if not record.get("system_of_record"):
            errors.append(f"{name}: missing system_of_record")
        if record.get("status") not in ALLOWED_STATUSES:
            errors.append(f"{name}: invalid registry status")
        if not _timestamp(record.get("updated_at")):
            errors.append(f"{name}: updated_at must be an ISO-8601 timestamp")
    if len(registry_ids) != len(set(registry_ids)):
        errors.append("duplicate registry_id")

    task = registry.get("task_registry", {})
    counts = task.get("status_counts", {})
    if sum(counts.values()) != task.get("open_non_pr_issue_count"):
        errors.append("task status counts do not reconcile to open task count")
    if task.get("ready_task_count", 0) < 0:
        errors.append("ready_task_count cannot be negative")

    controls = registry.get("financial_controls", {})
    if controls.get("zero_upfront_spend") is not True:
        errors.append("zero_upfront_spend must remain enabled")
    if controls.get("personal_funds_allowed") is not False:
        errors.append("personal_funds_allowed must remain false")
    if controls.get("borrowing_allowed") is not False:
        errors.append("borrowing_allowed must remain false")
    if controls.get("paid_credits_or_subscriptions_allowed") is not False:
        errors.append("paid_credits_or_subscriptions_allowed must remain false")
    recognition = controls.get("revenue_recognition", {})
    for field in (
        "requires_cleared_receipt",
        "requires_provider_reference",
        "excludes_projected_and_pending_amounts",
    ):
        if recognition.get(field) is not True:
            errors.append(f"revenue_recognition.{field} must be true")
    if controls.get("verified_revenue_pence") != 0:
        errors.append("verified_revenue_pence must match the empty verified ledger snapshot")

    if _secret_keys(registry):
        errors.append("registry contains a prohibited secret-like field")

    if check_files:
        for relative in (
            "data/finance_ledger.json",
            "data/ultron2/customer_delivery_registry.json",
            "data/ultron2/error_audit_registry.json",
        ):
            path = root / relative
            if not path.is_file():
                errors.append(f"missing persistent registry file: {relative}")
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                errors.append(f"invalid JSON in persistent registry file: {relative}")
                continue
            if relative.endswith("finance_ledger.json"):
                if not all(isinstance(data.get(key), list) for key in ("receipts", "spends", "audit")):
                    errors.append("finance ledger collections must be lists")
            elif relative.endswith("customer_delivery_registry.json"):
                if not all(isinstance(data.get(key), list) for key in ("customers", "deliveries")):
                    errors.append("customer delivery registry collections must be lists")
            elif relative.endswith("error_audit_registry.json"):
                events = data.get("events", [])
                event_ids = [event.get("event_id") for event in events if isinstance(event, dict)]
                if len(event_ids) != len(set(event_ids)):
                    errors.append("duplicate error audit event_id")
                if any(event.get("status") not in ALLOWED_STATUSES for event in events):
                    errors.append("error audit event has invalid status")
    return errors


def main() -> int:
    try:
        registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Cannot read ULTRON 2.0 registry: {exc}", file=sys.stderr)
        return 1
    errors = validate_registry(registry)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print("ULTRON 2.0 operating registry: valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

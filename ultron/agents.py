"""Safe, deterministic task handlers for the sixteen ULTRON roles.

These handlers prepare analysis and drafts only. They do not call external
services, send messages, publish listings, spend money, process payments or
dispatch orders.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

AGENT_OPERATIONS: dict[str, frozenset[str]] = {
    "NOVA": frozenset({"break_down_objective"}),
    "FORGE": frozenset({"code_review_checklist"}),
    "SALES": frozenset({"draft_reply"}),
    "OPS": frozenset({"fulfilment_readiness"}),
    "FINANCE": frozenset({"calculate_margin"}),
    "PIXEL": frozenset({"draft_product_listing"}),
    "SEO": frozenset({"keyword_brief"}),
    "GUARDIAN": frozenset({"security_gate"}),
    "PM": frozenset({"prioritise_tasks"}),
    "PRODUCT": frozenset({"product_quality_check"}),
    "SOURCING": frozenset({"supplier_evidence_check"}),
    "PRICING": frozenset({"calculate_unit_economics"}),
    "CUSTOMER": frozenset({"draft_customer_response"}),
    "GROWTH": frozenset({"draft_growth_experiment"}),
    "ANALYTICS": frozenset({"summarise_kpis"}),
    "AUTOMATION": frozenset({"workflow_readiness_check"}),
}

@dataclass(frozen=True)
class TaskResult:
    operation: str
    status: str
    output: dict[str, Any]

def _required_text(data: dict[str, Any], key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be a non-empty string")
    return value.strip()

def _text_list(data: dict[str, Any], key: str) -> list[str]:
    value = data.get(key, [])
    if not isinstance(value, list) or any(not isinstance(x, str) or not x.strip() for x in value):
        raise ValueError(f"{key} must be a list of non-empty strings")
    return [x.strip() for x in value]

def _required_flags(data: dict[str, Any], keys: tuple[str, ...]) -> list[str]:
    if any(type(data.get(key)) is not bool for key in keys):
        raise ValueError("all evidence checks must be explicit boolean values")
    return [key for key in keys if data[key] is not True]

def _required_amounts(data: dict[str, Any], keys: tuple[str, ...]) -> list[int]:
    if any(type(data.get(key)) is not int or data[key] < 0 for key in keys):
        raise ValueError("all money values must be non-negative integer pence")
    return [data[key] for key in keys]

def execute_task(agent: str, operation: str, data: dict[str, Any]) -> TaskResult:
    """Execute one allowlisted, side-effect-free operation for an agent."""
    agent = agent.upper()
    if agent not in AGENT_OPERATIONS:
        raise ValueError("unknown agent")
    if operation not in AGENT_OPERATIONS[agent]:
        raise PermissionError(f"{agent} is not permitted to execute {operation}")
    if not isinstance(data, dict):
        raise TypeError("task input must be a JSON object")

    if operation == "break_down_objective":
        objective = _required_text(data, "objective")
        constraints = _text_list(data, "constraints")
        output = {
            "objective": objective, "constraints": constraints,
            "steps": [
                "Confirm the requested outcome and acceptance evidence.",
                "Identify dependencies, access requirements and approval gates.",
                "Execute one bounded task at a time and record its evidence.",
                "Verify the outcome independently before marking it complete.",
            ],
            "approval_required_for": ["spending", "external messages", "publishing", "production changes"],
        }
    elif operation == "code_review_checklist":
        objective = _required_text(data, "objective")
        files = _text_list(data, "files")
        output = {
            "objective": objective, "files_to_review": files,
            "checks": [
                "Input validation and failure handling",
                "Authentication, authorization and secret handling",
                "Idempotency and concurrency behaviour",
                "Automated tests for success and failure paths",
                "Rollback, observability and evidence capture",
            ],
            "change_policy": "Prepare changes for review; do not deploy or merge automatically.",
        }
    elif operation == "draft_reply":
        context = _required_text(data, "lead_context")
        offer = _required_text(data, "offer")
        next_step = _required_text(data, "next_step")
        output = {
            "draft": f"Thank you for your enquiry. {context}\n\nWe can help with: {offer}.\n\n{next_step}",
            "delivery": "DRAFT_ONLY", "sent": False,
        }
    elif operation == "fulfilment_readiness":
        flags = ("payment_verified", "supplier_stock_verified", "delivery_method_verified", "customer_address_present")
        missing = _required_flags(data, flags)
        output = {
            "readiness": "READY_FOR_HUMAN_APPROVAL" if not missing else "BLOCKED",
            "missing_evidence": missing, "dispatch_performed": False,
        }
        return TaskResult(operation, "COMPLETED" if not missing else "BLOCKED", output)
    elif operation == "calculate_margin":
        amounts = ("revenue_pence", "cost_pence", "fees_pence")
        revenue, cost, fees = _required_amounts(data, amounts)
        profit = revenue - cost - fees
        output = {
            "revenue_pence": revenue, "cost_pence": cost, "fees_pence": fees,
            "gross_profit_pence": profit,
            "gross_margin_percent": round((profit / revenue) * 100, 2) if revenue else None,
            "currency": "GBP",
        }
    elif operation == "draft_product_listing":
        product = _required_text(data, "product_name")
        features = _text_list(data, "features")
        condition = _required_text(data, "condition")
        delivery = _required_text(data, "delivery")
        output = {
            "title": product[:80],
            "description": f"{product}. {condition}. " + " ".join(features) + f" Delivery: {delivery}.",
            "features": features, "publication": "DRAFT_ONLY", "published": False,
        }
    elif operation == "keyword_brief":
        topic = _required_text(data, "seed_topic")
        audience = _required_text(data, "audience")
        output = {
            "seed_topic": topic, "audience": audience,
            "research_tasks": [
                "Confirm buyer search intent from current search results.",
                "Collect relevant primary and competitor sources.",
                "Separate observed terms from inferred keyword ideas.",
                "Record source dates and any unavailable search-volume metrics.",
                "Map each approved keyword cluster to one useful page or listing.",
            ],
            "search_volume_claimed": False, "ranking_guaranteed": False,
        }
    elif operation == "security_gate":
        flags = (
            "secrets_secured", "least_privilege_configured", "approval_rules_defined",
            "data_minimised", "failure_path_tested", "rollback_defined",
        )
        missing = _required_flags(data, flags)
        output = {
            "gate": "PASS_FOR_REVIEW" if not missing else "BLOCKED",
            "missing_controls": missing, "security_approval_granted": False,
        }
        return TaskResult(operation, "COMPLETED" if not missing else "BLOCKED", output)
    elif operation == "prioritise_tasks":
        tasks = _text_list(data, "tasks")
        if not tasks:
            raise ValueError("tasks must contain at least one non-empty task")
        output = {
            "tasks_in_submitted_order": tasks,
            "next_task": tasks[0],
            "ordering_note": "Input order preserved; no unsupported priority score was invented.",
        }
    elif operation == "product_quality_check":
        product = _required_text(data, "product_name")
        verified = set(_text_list(data, "verified_fields"))
        required = {"product_identity", "specifications", "dimensions", "compatibility", "safety_evidence", "returns_warranty"}
        missing = sorted(required - verified)
        output = {
            "product_name": product, "verified_fields": sorted(verified),
            "missing_evidence": missing, "listing_ready": not missing,
        }
        return TaskResult(operation, "COMPLETED" if not missing else "BLOCKED", output)
    elif operation == "supplier_evidence_check":
        flags = (
            "legal_identity_verified", "reseller_permission_verified", "live_stock_verified",
            "dispatch_terms_verified", "returns_terms_verified", "traceability_verified",
        )
        missing = _required_flags(data, flags)
        output = {
            "supplier_status": "VERIFIED_FOR_HUMAN_REVIEW" if not missing else "UNVERIFIED",
            "missing_evidence": missing, "supplier_order_permitted": False,
        }
        return TaskResult(operation, "COMPLETED" if not missing else "BLOCKED", output)
    elif operation == "calculate_unit_economics":
        amounts = (
            "selling_price_pence", "product_cost_pence", "fulfilment_pence",
            "fees_pence", "packaging_pence", "returns_allowance_pence",
        )
        selling, product, fulfilment, fees, packaging, returns = _required_amounts(data, amounts)
        contribution = selling - product - fulfilment - fees - packaging - returns
        output = {
            "selling_price_pence": selling, "direct_costs_pence": product + fulfilment + fees + packaging + returns,
            "contribution_pence": contribution,
            "contribution_margin_percent": round(contribution / selling * 100, 2) if selling else None,
            "currency": "GBP", "selling_price_basis": "Enter ex-VAT price where VAT applies; verify tax treatment separately.",
            "positive_contribution": contribution > 0,
        }
    elif operation == "draft_customer_response":
        context = _required_text(data, "customer_context")
        facts = _text_list(data, "verified_facts")
        next_step = _required_text(data, "next_step")
        output = {
            "draft": f"Thank you for contacting us. {context}\n\n" + " ".join(facts) + f"\n\n{next_step}",
            "delivery": "DRAFT_ONLY", "sent": False, "refund_or_credit_issued": False,
        }
    elif operation == "draft_growth_experiment":
        hypothesis = _required_text(data, "hypothesis")
        channel = _required_text(data, "channel")
        metric = _required_text(data, "success_metric")
        days = data.get("time_window_days")
        budget = data.get("budget_pence")
        if type(days) is not int or days < 1:
            raise ValueError("time_window_days must be a positive integer")
        if type(budget) is not int or budget != 0:
            raise ValueError("budget_pence must be zero under the current no-spend rule")
        output = {
            "hypothesis": hypothesis, "channel": channel, "success_metric": metric,
            "time_window_days": days, "budget_pence": 0,
            "experiment_status": "DRAFT_ONLY", "launched": False,
        }
    elif operation == "summarise_kpis":
        keys = (
            "orders", "gross_sales_pence", "refunds_pence", "fees_pence",
            "costs_pence", "settled_cash_pence", "visits",
        )
        values = _required_amounts(data, keys)
        orders, sales, refunds, fees, costs, settled_cash, visits = values
        contribution = sales - refunds - fees - costs
        output = {
            "orders": orders, "gross_sales_pence": sales, "refunds_pence": refunds,
            "fees_pence": fees, "costs_pence": costs, "settled_cash_pence": settled_cash,
            "contribution_pence": contribution,
            "conversion_percent": round(orders / visits * 100, 2) if visits else None,
            "currency": "GBP", "source_values_reconciled": False,
        }
    elif operation == "workflow_readiness_check":
        flags = (
            "trigger_defined", "inputs_validated", "permissions_scoped",
            "failure_path_tested", "retry_bounded", "monitoring_defined", "rollback_defined",
        )
        missing = _required_flags(data, flags)
        output = {
            "workflow_status": "READY_FOR_HUMAN_APPROVAL" if not missing else "BLOCKED",
            "missing_controls": missing, "workflow_activated": False,
        }
        return TaskResult(operation, "COMPLETED" if not missing else "BLOCKED", output)
    else:
        raise PermissionError("operation has no registered handler")
    return TaskResult(operation, "COMPLETED", output)

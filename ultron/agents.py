"""Safe, deterministic task handlers grouped under four ULTRON agents.

Legacy capabilities remain available as allowlisted operations, but only the
four core agent identities can be scheduled. Handlers are side-effect-free.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ultron.employment.models import validate_opportunity_record
from ultron.employment.screening import screen_opportunity

AGENT_LABELS: dict[str, tuple[str, ...]] = {
    "REVENUE": ("agent:nova", "agent:sales", "agent:seo", "agent:growth", "agent:customer"),
    "COMMERCE": ("agent:product", "agent:sourcing", "agent:pricing", "agent:pixel"),
    "OPERATIONS": ("agent:forge", "agent:pm", "agent:automation", "agent:ops"),
    "FINANCE_CONTROL": ("agent:finance", "agent:guardian", "agent:analytics"),
}

# Any future handler that can create an external side effect must be listed here.
# The worker refuses to execute these operations without this exact authority tag.
OPERATION_AUTHORITY_ACTIONS: dict[str, str] = {
    "send_business_email": "message.send_routine",
    "contract_accept": "contract.accept",
    "contract_sign": "contract.sign",
    "contract_vary": "contract.vary",
    "contract_terminate": "contract.terminate",
    "contract_deliver": "contract.deliver",
    "legal_attest": "legal.attest",
    "financial_commit": "financial.commit",
    "payment_execute": "payment.execute",
    "refund_issue": "refund.issue",
    "credit_extend": "credit.extend",
    "subscription_create": "subscription.create",
    "spend_commit": "spend.commit",
    "settlement_accept": "settlement.accept",
    "guarantee_give": "guarantee.give",
}

SAFE_READONLY_OPERATIONS = frozenset({
    "break_down_objective", "department_work", "draft_reply", "keyword_brief",
    "draft_growth_experiment", "draft_customer_response",
    "draft_product_listing", "product_quality_check", "supplier_evidence_check",
    "calculate_unit_economics", "fulfilment_readiness",
    "code_review_checklist", "prioritise_tasks", "workflow_readiness_check",
    "calculate_margin", "security_gate", "summarise_kpis",
    "operational_controls_dry_run", "screen_employment_opportunity",
})


AGENT_OPERATIONS: dict[str, frozenset[str]] = {
    "REVENUE": frozenset({
        "break_down_objective", "department_work", "draft_reply", "keyword_brief",
        "draft_growth_experiment", "draft_customer_response",
        "screen_employment_opportunity",
    }),
    "COMMERCE": frozenset({
        "department_work", "draft_product_listing", "product_quality_check",
        "supplier_evidence_check", "calculate_unit_economics",
        "fulfilment_readiness",
    }),
    "OPERATIONS": frozenset({
        "department_work", "code_review_checklist", "prioritise_tasks",
        "workflow_readiness_check",
    }),
    "FINANCE_CONTROL": frozenset({
        "department_work", "calculate_margin", "security_gate", "summarise_kpis", "operational_controls_dry_run",
    }),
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
    """Execute one operation only when it belongs to the selected core agent."""
    agent = agent.upper()
    if agent not in AGENT_OPERATIONS:
        raise ValueError("unknown ULTRON core agent")
    if operation not in AGENT_OPERATIONS[agent]:
        raise PermissionError(f"{agent} is not permitted to execute {operation}")
    if not isinstance(data, dict):
        raise TypeError("task input must be a JSON object")

    if operation == "department_work":
        department = _required_text(data, "department").lower()
        if department not in {"marketing", "research", "development"}:
            raise ValueError("department must be marketing, research or development")
        objective = _required_text(data, "objective")
        context = _text_list(data, "context")
        constraints = _text_list(data, "constraints")
        workstreams = {
            "marketing": [
                "Identify the intended audience and compliant value proposition.",
                "Prepare original channel-specific copy and metadata as drafts.",
                "Check affiliate disclosure, product facts, link accuracy and asset rights.",
                "Record channel readiness; do not publish without verified standing authority.",
            ],
            "research": [
                "Gather current primary-source evidence for product, price and commission terms.",
                "Separate verified facts, owner-supplied claims and unknowns.",
                "Compare audience intent and competing information without inventing metrics.",
                "Attach source references and confidence limits to each finding.",
            ],
            "development": [
                "Inspect the existing repository and identify the smallest safe change.",
                "Write a failing behavioural test before changing production code.",
                "Implement on an isolated feature branch and run focused plus regression tests.",
                "Record test evidence and leave merge or deployment behind its approval gate.",
            ],
        }
        output = {
            "department": department,
            "objective": objective,
            "context": context,
            "constraints": constraints,
            "work_plan": workstreams[department],
            "delivery": "PLAN_ONLY_NOT_EXECUTED",
            "execution_performed": False,
            "verification_required": True,
            "external_actions_performed": False,
            "spend_pence": 0,
        }
        # A static checklist is a plan, not evidence that the requested work
        # was performed. Keep the lane blocked until real output is produced
        # and independently verified.
        return TaskResult(operation, "NOT_VERIFIED", output)
    elif operation == "break_down_objective":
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
    elif operation == "operational_controls_dry_run":
        from ultron.finance_controls import (
            FinanceLedger,
            authorize_publication,
            record_cleared_receipt,
            record_spend,
        )

        simulated_ledger = record_cleared_receipt(
            FinanceLedger(),
            receipt_id="DRY-RUN-ONLY",
            amount_pence=10_000,
            evidence_reference="SYNTHETIC-NOT-A-REAL-RECEIPT",
            received_on="2026-12-23",
            cleared=True,
        )
        overspend_blocked = False
        try:
            record_spend(
                simulated_ledger,
                spend_id="DRY-RUN-OVESPEND",
                amount_pence=5_001,
                purpose="synthetic overspend test",
                evidence_reference="SYNTHETIC-NOT-A-REAL-EXPENSE",
                spent_on="2026-12-23",
            )
        except PermissionError:
            overspend_blocked = True

        publication_audit = authorize_publication(
            channel="youtube",
            content_id="DRY-RUN-SYNTHETIC-AFFILIATE-CONTENT",
            compliant=True,
            affiliate=True,
            ad_disclosure=True,
            public_identity="AIRWISE UK",
            audit=[],
        )
        undisclosed_affiliate_blocked = False
        try:
            authorize_publication(
                channel="youtube",
                content_id="DRY-RUN-UNDISCLOSED-AFFILIATE",
                compliant=True,
                affiliate=True,
                ad_disclosure=False,
                public_identity="AIRWISE UK",
                audit=[],
            )
        except PermissionError:
            undisclosed_affiliate_blocked = True

        output = {
            "simulation_only": True,
            "synthetic_receipt_pence": 10_000,
            "reinvestment_available_pence": simulated_ledger.reinvest_available_pence,
            "retained_pence": simulated_ledger.retained_pence,
            "overspend_blocked": overspend_blocked,
            "approved_publication_authorized": bool(publication_audit),
            "undisclosed_affiliate_blocked": undisclosed_affiliate_blocked,
            "audit_events": [item["event"] for item in simulated_ledger.audit] +
            [item["event"] for item in publication_audit],
            "actual_spend": False,
            "actual_publication": False,
            "ledger_persisted": False,
            "external_actions_performed": False,
        }
        return TaskResult(operation, "COMPLETED", output)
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
    elif operation == "screen_employment_opportunity":
        if set(data) != {"record"}:
            raise ValueError("screen_employment_opportunity accepts exactly one public record")
        record = validate_opportunity_record(data["record"])
        screening = screen_opportunity(record)
        output = {
            "department": "NOVA",
            "opportunity_id": record.opportunity_id,
            "employer": record.employer,
            "title": record.title,
            "source_url": record.source_url,
            "captured_at": record.captured_at,
            "screening_status": screening.status,
            "reasons": list(screening.reasons),
            "risk_flags": list(screening.risk_flags),
            "priority_score": screening.priority_score,
            "score_factors": list(screening.score_factors),
            "external_actions_performed": False,
            "application_submitted": False,
            "employer_contacted": False,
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


def validate_authority_registry() -> None:
    """Fail closed if any allowlisted handler lacks an explicit safety classification."""
    registered = set().union(*AGENT_OPERATIONS.values())
    unclassified = registered - SAFE_READONLY_OPERATIONS - set(OPERATION_AUTHORITY_ACTIONS)
    ambiguous = registered & SAFE_READONLY_OPERATIONS & set(OPERATION_AUTHORITY_ACTIONS)
    if unclassified:
        raise RuntimeError(f"operations lack an authority classification: {sorted(unclassified)}")
    if ambiguous:
        raise RuntimeError(f"operations have conflicting authority classifications: {sorted(ambiguous)}")

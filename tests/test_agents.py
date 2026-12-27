import pytest

from ultron.agents import AGENT_OPERATIONS, execute_task


def test_four_core_agents_cover_all_eighteen_capabilities():
    expected = {"REVENUE", "COMMERCE", "OPERATIONS", "FINANCE_CONTROL"}
    assert set(AGENT_OPERATIONS) == expected
    all_operations = [operation for operations in AGENT_OPERATIONS.values() for operation in operations]
    assert len(all_operations) == 22
    assert len(set(all_operations)) == 19


def test_agent_cannot_execute_another_agents_operation():
    with pytest.raises(PermissionError, match="not permitted"):
        execute_task("REVENUE", "calculate_margin", {"revenue_pence": 100, "cost_pence": 20, "fees_pence": 5})


def test_finance_calculates_margin_using_integer_pence():
    result = execute_task("FINANCE_CONTROL", "calculate_margin", {
        "revenue_pence": 900, "cost_pence": 300, "fees_pence": 50
    })
    assert result.status == "COMPLETED"
    assert result.output["gross_profit_pence"] == 550
    assert result.output["gross_margin_percent"] == 61.11


def test_finance_rejects_float_currency_values():
    with pytest.raises(ValueError, match="non-negative integer pence"):
        execute_task("FINANCE_CONTROL", "calculate_margin", {
            "revenue_pence": 9.0, "cost_pence": 3, "fees_pence": 1
        })


def test_sales_output_is_draft_only():
    result = execute_task("REVENUE", "draft_reply", {
        "lead_context": "You asked about our audit service",
        "offer": "a fixed-price audit",
        "next_step": "Reply if you would like the scope",
    })
    assert result.output["sent"] is False
    assert result.output["delivery"] == "DRAFT_ONLY"


def test_ops_blocks_missing_payment_or_stock_evidence():
    result = execute_task("COMMERCE", "fulfilment_readiness", {
        "payment_verified": False,
        "supplier_stock_verified": True,
        "delivery_method_verified": True,
        "customer_address_present": True,
    })
    assert result.status == "BLOCKED"
    assert result.output["dispatch_performed"] is False
    assert result.output["missing_evidence"] == ["payment_verified"]


def test_pixel_listing_is_not_published():
    result = execute_task("COMMERCE", "draft_product_listing", {
        "product_name": "Portable safety gate",
        "features": ["Pressure fit", "Adjustable width"],
        "condition": "New",
        "delivery": "UK tracked delivery",
    })
    assert result.output["published"] is False
    assert result.output["publication"] == "DRAFT_ONLY"


def test_nova_requires_an_objective():
    with pytest.raises(ValueError, match="objective"):
        execute_task("REVENUE", "break_down_objective", {"constraints": []})


def test_forge_returns_review_checks_without_deploying():
    result = execute_task("OPERATIONS", "code_review_checklist", {
        "objective": "Review webhook signature verification",
        "files": ["ultron/webhooks.py"],
    })
    assert "Authentication, authorization and secret handling" in result.output["checks"]
    assert "do not deploy" in result.output["change_policy"]


def test_seo_creates_research_brief_without_claiming_search_volume():
    result = execute_task("REVENUE", "keyword_brief", {
        "seed_topic": "UK pet travel accessories",
        "audience": "UK dog owners",
    })
    assert result.status == "COMPLETED"
    assert result.output["search_volume_claimed"] is False
    assert result.output["ranking_guaranteed"] is False


def test_guardian_blocks_missing_security_controls():
    result = execute_task("FINANCE_CONTROL", "security_gate", {
        "secrets_secured": True,
        "least_privilege_configured": True,
        "approval_rules_defined": True,
        "data_minimised": False,
        "failure_path_tested": False,
        "rollback_defined": True,
    })
    assert result.status == "BLOCKED"
    assert result.output["security_approval_granted"] is False
    assert result.output["missing_controls"] == ["data_minimised", "failure_path_tested"]


def test_pm_preserves_user_supplied_task_order():
    result = execute_task("OPERATIONS", "prioritise_tasks", {"tasks": ["verify supplier", "calculate margin"]})
    assert result.output["next_task"] == "verify supplier"


def test_product_blocks_incomplete_product_evidence():
    result = execute_task("COMMERCE", "product_quality_check", {
        "product_name": "Portable gate",
        "verified_fields": ["product_identity", "dimensions"],
    })
    assert result.status == "BLOCKED"
    assert result.output["listing_ready"] is False
    assert "safety_evidence" in result.output["missing_evidence"]


def test_sourcing_blocks_unverified_supplier():
    result = execute_task("COMMERCE", "supplier_evidence_check", {
        "legal_identity_verified": True,
        "reseller_permission_verified": False,
        "live_stock_verified": True,
        "dispatch_terms_verified": True,
        "returns_terms_verified": True,
        "traceability_verified": False,
    })
    assert result.status == "BLOCKED"
    assert result.output["supplier_order_permitted"] is False


def test_pricing_calculates_contribution_in_integer_pence():
    result = execute_task("COMMERCE", "calculate_unit_economics", {
        "selling_price_pence": 5000,
        "product_cost_pence": 2000,
        "fulfilment_pence": 400,
        "fees_pence": 250,
        "packaging_pence": 100,
        "returns_allowance_pence": 150,
    })
    assert result.output["contribution_pence"] == 2100
    assert result.output["positive_contribution"] is True


def test_customer_response_is_draft_only():
    result = execute_task("REVENUE", "draft_customer_response", {
        "customer_context": "You asked where your order is.",
        "verified_facts": ["The supplier has confirmed dispatch."],
        "next_step": "We will share tracking when it is received.",
    })
    assert result.output["sent"] is False
    assert result.output["refund_or_credit_issued"] is False


def test_growth_experiment_rejects_nonzero_budget():
    with pytest.raises(ValueError, match="must be zero"):
        execute_task("REVENUE", "draft_growth_experiment", {
            "hypothesis": "A buying guide improves organic clicks",
            "channel": "Shopify blog",
            "success_metric": "Organic visits",
            "time_window_days": 14,
            "budget_pence": 100,
        })


def test_growth_experiment_is_not_launched():
    result = execute_task("REVENUE", "draft_growth_experiment", {
        "hypothesis": "A buying guide improves organic clicks",
        "channel": "Shopify blog",
        "success_metric": "Organic visits",
        "time_window_days": 14,
        "budget_pence": 0,
    })
    assert result.output["launched"] is False


def test_analytics_calculates_conversion_and_keeps_cash_separate():
    result = execute_task("FINANCE_CONTROL", "summarise_kpis", {
        "orders": 5,
        "gross_sales_pence": 10000,
        "refunds_pence": 500,
        "fees_pence": 300,
        "costs_pence": 4000,
        "settled_cash_pence": 7000,
        "visits": 200,
    })
    assert result.output["conversion_percent"] == 2.5
    assert result.output["contribution_pence"] == 5200
    assert result.output["settled_cash_pence"] == 7000
    assert result.output["source_values_reconciled"] is False


def test_automation_blocks_missing_monitoring_and_rollback():
    result = execute_task("OPERATIONS", "workflow_readiness_check", {
        "trigger_defined": True,
        "inputs_validated": True,
        "permissions_scoped": True,
        "failure_path_tested": True,
        "retry_bounded": True,
        "monitoring_defined": False,
        "rollback_defined": False,
    })
    assert result.status == "BLOCKED"
    assert result.output["workflow_activated"] is False
    assert result.output["missing_controls"] == ["monitoring_defined", "rollback_defined"]


def test_finance_controls_dry_run_exercises_policy_without_external_actions():
    result = execute_task("FINANCE_CONTROL", "operational_controls_dry_run", {})
    assert result.status == "COMPLETED"
    assert result.output["simulation_only"] is True
    assert result.output["reinvestment_available_pence"] == 5000
    assert result.output["retained_pence"] == 5000
    assert result.output["overspend_blocked"] is True
    assert result.output["approved_publication_authorized"] is True
    assert result.output["undisclosed_affiliate_blocked"] is True
    assert result.output["actual_spend"] is False
    assert result.output["actual_publication"] is False
    assert result.output["external_actions_performed"] is False


@pytest.mark.parametrize("agent", ["REVENUE", "COMMERCE", "OPERATIONS", "FINANCE_CONTROL"])
@pytest.mark.parametrize("department", ["marketing", "research", "development"])
def test_department_work_plan_is_not_marked_complete_or_verified(agent, department):
    result = execute_task(agent, "department_work", {
        "department": department,
        "objective": "Advance the AIRWISE UK Shark affiliate campaign",
        "context": ["Use only verified product facts"],
        "constraints": ["zero spend", "draft only"],
    })
    assert result.status == "NOT_VERIFIED"
    assert result.output["delivery"] == "PLAN_ONLY_NOT_EXECUTED"
    assert result.output["verification_required"] is True
    assert result.output["external_actions_performed"] is False
    assert result.output["spend_pence"] == 0

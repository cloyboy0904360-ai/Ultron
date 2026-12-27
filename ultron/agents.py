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
    "draft_growth_experiment", "draft_customer_response", "draft_product_listing",
    "product_quality_check", "supplier_evidence_check", "calculate_unit_economics",
    "fulfilment_readiness", "code_review_checklist", "prioritise_tasks",
    "workflow_readiness_check", "calculate_margin", "security_gate",
    "summarise_kpis", "operational_controls_dry_run", "screen_employment_opportunity",
})

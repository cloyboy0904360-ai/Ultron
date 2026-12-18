import pytest


def test_tool_executor_routes_registered_operation_through_permission_policy():
    from ultron.tool_executor import ToolExecutor

    result = ToolExecutor().execute("FINANCE_CONTROL", "calculate_margin", {
        "revenue_pence": 900, "cost_pence": 300, "fees_pence": 50
    })
    assert result.output["gross_profit_pence"] == 550


def test_tool_executor_rejects_operation_outside_selected_agent_scope():
    from ultron.tool_executor import ToolExecutor

    with pytest.raises(PermissionError, match="not permitted"):
        ToolExecutor().execute("REVENUE", "calculate_margin", {
            "revenue_pence": 900, "cost_pence": 300, "fees_pence": 50
        })


def test_tool_executor_rejects_unregistered_tool_operation():
    from ultron.tool_executor import ToolExecutor

    with pytest.raises(PermissionError, match="no permission mapping"):
        ToolExecutor().execute("OPERATIONS", "send_money", {})

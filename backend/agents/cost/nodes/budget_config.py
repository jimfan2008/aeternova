import uuid
from datetime import datetime, timezone

from backend.agents.cost.state import CostState, BudgetItem

VALID_HIERARCHIES = ["集团", "公司", "部门", "AI"]
VALID_OVERRUN_POLICIES = ["预警", "阻断"]


async def budget_config(state: CostState) -> CostState:
    hierarchy = state.get("hierarchy", "")
    total_amount = state.get("total_amount", 0.0)
    used_amount = state.get("used_amount", 0.0)
    alert_threshold = state.get("alert_threshold", 80.0)
    overrun_policy = state.get("overrun_policy", "预警")

    if hierarchy not in VALID_HIERARCHIES:
        raise ValueError(f"无效层级: {hierarchy}，必须为 {VALID_HIERARCHIES}")
    if total_amount <= 0:
        raise ValueError("总额必须大于0")
    if not (0 <= alert_threshold <= 100):
        raise ValueError("预警阈值必须在0-100%之间")
    if overrun_policy not in VALID_OVERRUN_POLICIES:
        raise ValueError(f"超限策略必须为 {VALID_OVERRUN_POLICIES}")

    budget: BudgetItem = {
        "budget_id": str(uuid.uuid4()),
        "hierarchy": hierarchy,
        "budget_type": state.get("budget_type", "general"),
        "total_amount": total_amount,
        "used_amount": used_amount,
        "alert_threshold": alert_threshold,
        "overrun_policy": overrun_policy,
        "org_node_id": state.get("budget", {}).get("org_node_id", ""),
        "company_id": state.get("budget", {}).get("company_id", ""),
        "start_time": datetime.now(timezone.utc).isoformat(),
        "end_time": "",
    }

    state["budget"] = budget
    child_budgets = state.get("child_budgets", [])
    if child_budgets:
        sum_children = sum(b.get("total_amount", 0) for b in child_budgets)
        if sum_children > total_amount:
            raise ValueError(
                f"子预算分配总额({sum_children})超过上级预算总额({total_amount})"
            )

    state["child_budgets"] = child_budgets
    return state

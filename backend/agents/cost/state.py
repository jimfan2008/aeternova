from typing import TypedDict

BUDGET_HIERARCHY = {"集团", "公司", "部门", "AI"}
BUDGET_POLICY = {"预警", "阻断"}


class BudgetItem(TypedDict, total=False):
    budget_id: str
    hierarchy: str
    budget_type: str
    total_amount: float
    used_amount: float
    alert_threshold: float
    overrun_policy: str
    org_node_id: str
    company_id: str
    start_time: str
    end_time: str


class CostState(TypedDict, total=False):
    budget: BudgetItem
    hierarchy: str
    budget_type: str
    total_amount: float
    used_amount: float
    alert_threshold: float
    overrun_policy: str
    child_budgets: list[BudgetItem]
    cost_alerts: list[dict]
    cost_reports: list[dict]

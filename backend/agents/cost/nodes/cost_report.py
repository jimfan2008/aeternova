from datetime import datetime, timezone

from backend.agents.cost.state import CostState


async def cost_report(state: CostState) -> CostState:
    budget = state.get("budget", {})
    reports = state.get("cost_reports", [])

    total = budget.get("total_amount", 0.0)
    used = budget.get("used_amount", 0.0)
    usage_pct = round((used / total * 100), 2) if total > 0 else 0.0

    report = {
        "report_id": f"CR-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "hierarchy": budget.get("hierarchy", ""),
        "budget_type": budget.get("budget_type", ""),
        "total_amount": total,
        "used_amount": used,
        "usage_percentage": usage_pct,
        "alert_threshold": budget.get("alert_threshold", 80.0),
        "overrun_policy": budget.get("overrun_policy", "预警"),
        "child_budgets": state.get("child_budgets", []),
        "alerts": state.get("cost_alerts", []),
        "high_cost_items": [],
    }

    if used > total * 0.5:
        report["high_cost_items"].append({
            "item": budget.get("budget_type", "general"),
            "percentage": usage_pct,
            "suggestion": "关注成本增长趋势，建议优化资源使用",
        })

    reports.append(report)
    state["cost_reports"] = reports
    return state

from backend.agents.cost.state import CostState


async def cost_monitor(state: CostState) -> CostState:
    budget = state.get("budget", {})
    if not budget:
        return state

    total = budget.get("total_amount", 0.0)
    used = budget.get("used_amount", 0.0)
    threshold = budget.get("alert_threshold", 80.0)
    overrun_policy = budget.get("overrun_policy", "预警")

    if total <= 0:
        return state

    usage_pct = (used / total) * 100
    alerts = state.get("cost_alerts", [])

    if usage_pct >= 100:
        alert = {
            "type": "overrun",
            "message": f"预算使用已达{usage_pct:.1f}%，已阻断新任务创建，请审批追加预算",
            "timestamp": __import__("datetime").datetime.now(
                __import__("datetime").timezone.utc
            ).isoformat(),
        }
        alerts.append(alert)
        state["cost_alerts"] = alerts

        if overrun_policy == "阻断":
            budget["blocked"] = True
    elif usage_pct >= threshold:
        alert = {
            "type": "warning",
            "message": f"预算使用已达{usage_pct:.1f}%，超过预警阈值{threshold}%",
            "timestamp": __import__("datetime").datetime.now(
                __import__("datetime").timezone.utc
            ).isoformat(),
        }
        alerts.append(alert)
        state["cost_alerts"] = alerts

    state["budget"] = budget
    return state

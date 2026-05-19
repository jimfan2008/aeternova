from typing import Any


_budgets: dict[str, dict] = {}
_threshold_warning = 80.0
_threshold_block = 100.0


async def register_budget(budget_id: str, total: float, used: float = 0.0) -> dict:
    _budgets[budget_id] = {
        "budget_id": budget_id,
        "total": total,
        "used": used,
        "usage_pct": (used / total * 100) if total > 0 else 0,
    }
    return _budgets[budget_id]


async def check_budget_threshold(budget_id: str) -> dict:
    budget = _budgets.get(budget_id)
    if not budget:
        return {"alert": False, "budget_id": budget_id, "usage_pct": 0}

    usage_pct = budget["usage_pct"]
    result = {"budget_id": budget_id, "usage_pct": usage_pct}

    if usage_pct >= _threshold_block:
        result["alert"] = True
        result["level"] = "blocked"
        result["action"] = "block_new_tasks"
        result["reasoning_triggered"] = True
    elif usage_pct >= _threshold_warning:
        result["alert"] = True
        result["level"] = "warning"
        result["action"] = "notify"
        result["reasoning_triggered"] = True
    else:
        result["alert"] = False
        result["level"] = "normal"
        result["reasoning_triggered"] = False

    return result


async def trigger_cost_reasoning(budget_id: str) -> dict:
    result = await check_budget_threshold(budget_id)
    if result.get("reasoning_triggered"):
        return {
            "reasoning": "AI成本决策推理已触发",
            "budget_id": budget_id,
            "budget_context": _budgets.get(budget_id, {}),
        }
    return {"reasoning": "无需推理", "budget_id": budget_id}

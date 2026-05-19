from backend.agents.goal.state import GoalState


async def goal_align(state: GoalState) -> GoalState:
    target_value = state.get("target_value", 0.0)
    current_value = state.get("current_value", 0.0)
    decomposition_plan = state.get("decomposition_plan", [])

    if decomposition_plan:
        sum_children = sum(g.get("target_value", 0.0) for g in decomposition_plan)
        delta = abs(sum_children - target_value)
        deviation_pct = round((delta / target_value * 100) if target_value > 0 else 0.0, 2)
        is_aligned = delta < 0.001
        detail = ""
        if not is_aligned:
            detail = f"子目标值之和({sum_children})与父目标值({target_value})偏差{deviation_pct}%"
        else:
            detail = "对齐校验通过"
        state["alignment_status"] = {
            "is_aligned": is_aligned,
            "deviation": deviation_pct,
            "deviation_detail": detail,
        }
    else:
        state["alignment_status"] = {
            "is_aligned": True,
            "deviation": 0.0,
            "deviation_detail": "无下级目标，无需对齐",
        }

    return state

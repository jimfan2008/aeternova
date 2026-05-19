from backend.agents.goal.state import GoalState


async def goal_adjust(state: GoalState) -> GoalState:
    target_value = state.get("target_value", 0.0)
    if target_value <= 0:
        raise ValueError("调整后的目标值必须大于0")

    state["target_value"] = target_value
    state["alignment_status"] = {
        "is_aligned": False,
        "deviation": 0.0,
        "deviation_detail": "目标已调整，需重新拆解和对齐",
    }
    return state

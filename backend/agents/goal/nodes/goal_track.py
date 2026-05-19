from backend.agents.goal.state import GoalState


async def goal_track(state: GoalState) -> GoalState:
    target_value = state.get("target_value", 0.0)
    current_value = state.get("current_value", 0.0)

    if target_value > 0:
        progress = min(round((current_value / target_value) * 100, 2), 100.0)
    else:
        progress = 0.0

    state["current_value"] = current_value
    state["alignment_status"] = state.get("alignment_status", {
        "is_aligned": True,
        "deviation": 0.0,
        "deviation_detail": "",
    })
    return state

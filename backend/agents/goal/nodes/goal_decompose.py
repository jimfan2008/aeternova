from backend.agents.goal.state import GoalState, Goal

HIERARCHY_CHAIN = {"集团": "公司", "公司": "部门", "部门": "AI"}


async def goal_decompose(state: GoalState) -> GoalState:
    hierarchy = state.get("goal_hierarchy", "")
    if hierarchy not in HIERARCHY_CHAIN:
        raise ValueError(f"层级 {hierarchy} 无法继续拆解")

    target_value = state.get("target_value", 0.0)
    child_count = len(state.get("child_goals", []))
    if child_count == 0:
        child_count = 2

    child_value = target_value / child_count
    child_hierarchy = HIERARCHY_CHAIN[hierarchy]

    children: list[Goal] = []
    for i in range(child_count):
        child: Goal = {
            "goal_id": f"{state.get('goal_id', '')}-child-{i}",
            "name": f"{hierarchy}目标子项{i+1}",
            "hierarchy": child_hierarchy,
            "target_value": child_value,
            "current_value": 0.0,
            "parent_goal": state.get("goal_id", ""),
            "child_goals": [],
        }
        children.append(child)

    sum_values = sum(c["target_value"] for c in children)
    deviation = abs(sum_values - target_value)
    if deviation > 0.001:
        children[-1]["target_value"] += target_value - sum_values

    state["decomposition_plan"] = children
    state["child_goals"] = [c["goal_id"] for c in children]
    state["alignment_status"] = {
        "is_aligned": True,
        "deviation": 0.0,
        "deviation_detail": "拆解完成，子目标之和等于父目标值",
    }
    return state

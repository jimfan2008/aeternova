import uuid
from datetime import datetime, timezone

from backend.agents.goal.state import GoalState


VALID_HIERARCHIES = ["集团", "公司", "部门", "AI"]
VALID_STATUSES = ["草稿", "执行中", "已完成", "已关闭"]


async def goal_create(state: GoalState) -> GoalState:
    goal_id = state.get("goal_id") or str(uuid.uuid4())
    hierarchy = state.get("goal_hierarchy", "")
    target_value = state.get("target_value", 0.0)

    if hierarchy not in VALID_HIERARCHIES:
        raise ValueError(f"无效的层级: {hierarchy}，必须为 {VALID_HIERARCHIES}")

    if target_value <= 0:
        raise ValueError("目标值必须大于0")

    state["goal_id"] = goal_id
    state["current_value"] = state.get("current_value", 0.0)
    state["child_goals"] = state.get("child_goals", [])
    state["alignment_status"] = {
        "is_aligned": True,
        "deviation": 0.0,
        "deviation_detail": "",
    }
    return state

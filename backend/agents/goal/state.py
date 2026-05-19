from typing import TypedDict


class AlignmentStatus(TypedDict, total=False):
    is_aligned: bool
    deviation: float
    deviation_detail: str


class Goal(TypedDict, total=False):
    goal_id: str
    name: str
    description: str
    hierarchy: str
    target_value: float
    current_value: float
    deadline: str
    responsible_person: str
    parent_goal: str
    child_goals: list[str]


class GoalState(TypedDict, total=False):
    goal_id: str
    goal_hierarchy: str
    parent_goal: str
    child_goals: list[str]
    target_value: float
    current_value: float
    alignment_status: AlignmentStatus
    decomposition_plan: list[Goal]

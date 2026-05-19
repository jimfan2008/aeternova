from typing import TypedDict, Optional


class Task(TypedDict):
    task_id: str
    description: str
    dependencies: list[str]
    required_capability: str


class CollaborationState(TypedDict):
    task_id: str
    sub_tasks: list[Task]
    agent_assignments: dict[str, str]
    collaboration_graph: Optional[dict]


def create_initial_state(task_id: str) -> CollaborationState:
    return CollaborationState(
        task_id=task_id,
        sub_tasks=[],
        agent_assignments={},
        collaboration_graph=None,
    )

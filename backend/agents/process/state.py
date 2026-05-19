from typing import TypedDict


class ProcessState(TypedDict, total=False):
    process_id: str
    process_graph: dict
    current_node: str
    execution_context: dict
    goal_alignment: str

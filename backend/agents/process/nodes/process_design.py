import uuid

from backend.agents.process.state import ProcessState


async def process_design(state: ProcessState) -> ProcessState:
    process_id = state.get("process_id") or str(uuid.uuid4())
    goal_alignment = state.get("goal_alignment", "")

    if not goal_alignment:
        raise ValueError("流程必须关联至少一个目标")

    state["process_id"] = process_id
    state["current_node"] = "start"
    state["process_graph"] = state.get("process_graph", {
        "nodes": [],
        "edges": [],
        "triggers": [],
    })
    state["execution_context"] = state.get("execution_context", {})
    return state

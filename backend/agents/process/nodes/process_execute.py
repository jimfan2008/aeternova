import uuid

from backend.agents.process.state import ProcessState


async def process_execute(state: ProcessState) -> ProcessState:
    process_graph = state.get("process_graph", {})
    nodes = process_graph.get("nodes", [])
    current_node = state.get("current_node", "")

    if current_node and current_node in nodes:
        exec_node = next((n for n in nodes if n.get("id") == current_node), None)
        if exec_node:
            exec_type = exec_node.get("type", "auto")
            if exec_type == "human_decision":
                state["execution_context"] = {
                    **(state.get("execution_context", {})),
                    "waiting_for_approval": True,
                    "current_node_id": current_node,
                }
                return state

    state["execution_context"] = {
        **(state.get("execution_context", {})),
        "last_executed": current_node,
        "execution_time": str(uuid.uuid4()),
    }
    return state

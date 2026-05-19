from backend.agents.process.state import ProcessState


ROUTE_TYPES = ["serial", "parallel", "branch", "merge"]


async def process_route(state: ProcessState) -> ProcessState:
    process_graph = state.get("process_graph", {})
    edges = process_graph.get("edges", [])
    current_node = state.get("current_node", "")

    next_edges = [e for e in edges if e.get("from") == current_node]
    if not next_edges:
        state["current_node"] = "end"
        return state

    route_type = next_edges[0].get("type", "serial")
    if route_type not in ROUTE_TYPES:
        route_type = "serial"

    execution_context = state.get("execution_context", {})
    execution_context["route_type"] = route_type

    if route_type == "branch":
        rejection = next_edges[0].get("rejection", False)
        if rejection:
            execution_context["skipped"] = True
            next_node = next_edges[0].get("rejection_target", "")
        else:
            next_node = next_edges[0].get("to", "")
    elif route_type == "parallel":
        next_node = next_edges[0].get("to", "")
    else:
        next_node = next_edges[0].get("to", "")

    state["current_node"] = next_node
    state["execution_context"] = execution_context
    return state

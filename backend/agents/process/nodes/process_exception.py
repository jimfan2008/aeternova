from backend.agents.process.state import ProcessState

MAX_RETRIES = 3
MAX_CYCLE_DETECTIONS = 5


async def process_exception(state: ProcessState) -> ProcessState:
    execution_context = state.get("execution_context", {})
    error = execution_context.get("error", "")

    if not error:
        return state

    retry_count = execution_context.get("retry_count", 0)
    if retry_count < MAX_RETRIES:
        execution_context["retry_count"] = retry_count + 1
        execution_context["error"] = ""
        execution_context["status"] = "retrying"
    else:
        execution_context["status"] = "paused"
        execution_context["notified"] = True

    execution_history = execution_context.get("execution_history", [])
    node_visits = [h.get("node") for h in execution_history if h.get("node")]

    if len(node_visits) >= MAX_CYCLE_DETECTIONS:
        recent = node_visits[-MAX_CYCLE_DETECTIONS:]
        if len(set(recent)) <= 2:
            execution_context["status"] = "terminated"
            execution_context["cycle_detected"] = True
            execution_context["notified"] = True

    state["execution_context"] = execution_context
    return state

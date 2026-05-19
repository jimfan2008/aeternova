from datetime import datetime, timezone

from backend.agents.process.state import ProcessState


async def process_trace(state: ProcessState) -> ProcessState:
    execution_context = state.get("execution_context", {})
    traces = execution_context.get("traces", [])

    trace_entry = {
        "node": state.get("current_node", ""),
        "executor": execution_context.get("executor", "system"),
        "time": datetime.now(timezone.utc).isoformat(),
        "result": execution_context.get("result", "completed"),
    }
    traces.append(trace_entry)

    execution_context["traces"] = traces
    state["execution_context"] = execution_context
    return state

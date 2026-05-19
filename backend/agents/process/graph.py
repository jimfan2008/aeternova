from langgraph.graph import StateGraph, END

from backend.agents.process.state import ProcessState
from backend.agents.process.nodes.process_design import process_design
from backend.agents.process.nodes.process_execute import process_execute
from backend.agents.process.nodes.process_route import process_route
from backend.agents.process.nodes.process_exception import process_exception
from backend.agents.process.nodes.process_trace import process_trace


def route_after_execute(state: ProcessState) -> str:
    context = state.get("execution_context", {})
    error = context.get("error", "")
    if error:
        return "exception"
    next_node = state.get("current_node", "")
    if next_node == "end":
        return "trace"
    return "route"


workflow = StateGraph(ProcessState)

workflow.add_node("process_design", process_design)
workflow.add_node("process_execute", process_execute)
workflow.add_node("process_route", process_route)
workflow.add_node("process_exception", process_exception)
workflow.add_node("process_trace", process_trace)

workflow.set_entry_point("process_design")

workflow.add_edge("process_design", "process_execute")
workflow.add_conditional_edges("process_execute", route_after_execute, {
    "exception": "process_exception",
    "route": "process_route",
    "trace": "process_trace",
})
workflow.add_edge("process_route", "process_execute")
workflow.add_edge("process_exception", "process_trace")
workflow.add_edge("process_trace", END)

process_graph = workflow.compile()

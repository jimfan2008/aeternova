from langgraph.graph import StateGraph, END

from backend.agents.goal.state import GoalState
from backend.agents.goal.nodes.goal_create import goal_create
from backend.agents.goal.nodes.goal_decompose import goal_decompose
from backend.agents.goal.nodes.goal_align import goal_align
from backend.agents.goal.nodes.goal_track import goal_track
from backend.agents.goal.nodes.goal_adjust import goal_adjust


def should_align(state: GoalState) -> str:
    alignment = state.get("alignment_status", {})
    is_aligned = alignment.get("is_aligned", True)
    if is_aligned:
        return "confirmed"
    return "adjust"


workflow = StateGraph(GoalState)

workflow.add_node("goal_create", goal_create)
workflow.add_node("goal_decompose", goal_decompose)
workflow.add_node("goal_align", goal_align)
workflow.add_node("goal_track", goal_track)
workflow.add_node("goal_adjust", goal_adjust)

workflow.set_entry_point("goal_create")

workflow.add_edge("goal_create", "goal_decompose")
workflow.add_edge("goal_decompose", "goal_align")
workflow.add_conditional_edges("goal_align", should_align, {
    "confirmed": "goal_track",
    "adjust": "goal_adjust",
})
workflow.add_edge("goal_adjust", "goal_decompose")
workflow.add_edge("goal_track", END)

goal_graph = workflow.compile()

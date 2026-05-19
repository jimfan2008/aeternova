from langgraph.graph import StateGraph, END

from backend.agents.cost.state import CostState
from backend.agents.cost.nodes.budget_config import budget_config
from backend.agents.cost.nodes.cost_monitor import cost_monitor
from backend.agents.cost.nodes.cost_report import cost_report


def should_alert(state: CostState) -> str:
    alerts = state.get("cost_alerts", [])
    if not alerts:
        return "normal"
    return "alert"


workflow = StateGraph(CostState)

workflow.add_node("budget_config", budget_config)
workflow.add_node("cost_monitor", cost_monitor)
workflow.add_node("cost_report", cost_report)

workflow.set_entry_point("budget_config")

workflow.add_edge("budget_config", "cost_monitor")
workflow.add_conditional_edges("cost_monitor", should_alert, {
    "normal": "cost_report",
    "alert": "cost_report",
})
workflow.add_edge("cost_report", END)

cost_graph = workflow.compile()

from typing import Any, Callable
from .state import GovernanceState, create_initial_governance_state


def route_by_severity(state: GovernanceState) -> str:
    anomalies = state.get("anomalies", [])
    if not anomalies:
        return "ai_autonomous"
    for anm in anomalies:
        if anm.get("severity") == "high":
            return "notify_governance"
    return "ai_autonomous"


class GovernanceGraph:
    def __init__(self):
        self.nodes: dict[str, Callable] = {}
        self.edges: list[dict] = []
        self.condition_edges: list[dict] = []

    def add_node(self, name: str, func: Callable) -> None:
        self.nodes[name] = func

    def add_edge(self, from_node: str, to_node: str) -> None:
        self.edges.append({"from": from_node, "to": to_node})

    def add_condition_edge(self, from_node: str, condition_func: Callable,
                           branches: dict[str, str]) -> None:
        self.condition_edges.append({
            "from": from_node,
            "condition": condition_func,
            "branches": branches,
        })

    async def run(self, state: GovernanceState) -> GovernanceState:
        current = "aggregate"
        while current:
            if current in self.nodes:
                func = self.nodes[current]
                result = await func(state)
                if isinstance(result, dict):
                    state.update(result)
            next_node = None
            for edge in self.edges:
                if edge["from"] == current:
                    next_node = edge["to"]
            for cond_edge in self.condition_edges:
                if cond_edge["from"] == current:
                    branch = cond_edge["condition"](state)
                    next_node = cond_edge["branches"].get(branch, next_node)
            current = next_node if next_node and next_node in self.nodes else None
        return state


def create_default_graph() -> GovernanceGraph:
    graph = GovernanceGraph()
    from .nodes.metrics_aggregate import aggregate_full_dashboard
    from .nodes.anomaly_detect import detect_anomalies
    from .nodes.approval_process import process_approval_workflow
    from .nodes.decision_record import record_decision

    graph.add_node("aggregate", aggregate_full_dashboard)
    graph.add_node("detect", detect_anomalies)
    graph.add_node("approve", process_approval_workflow)
    graph.add_node("record", lambda s: s)

    graph.add_edge("aggregate", "detect")
    graph.add_condition_edge("detect", route_by_severity, {
        "ai_autonomous": "approve",
        "notify_governance": "record",
    })
    graph.add_edge("approve", "record")
    return graph

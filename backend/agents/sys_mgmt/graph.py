from typing import Any, Callable
from .state import SysMgmtState, create_initial_sysmgmt_state


def route_by_risk_condition(state: SysMgmtState) -> str:
    risk = "low"
    if hasattr(state, "risk_level") or "risk_level" in state:
        risk = state.get("risk_level", "low")
    return {
        "low": "ai_execute",
        "medium": "management_notify",
        "high": "governance_approval",
    }.get(risk, "ai_execute")


def route_verify(state: SysMgmtState) -> str:
    verification = state.get("verification", {})
    if verification.get("all_success", False):
        return "complete"
    return "rollback"


class SysMgmtGraph:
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

    async def run(self, state: SysMgmtState) -> SysMgmtState:
        current = "understand"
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


def create_default_graph() -> SysMgmtGraph:
    graph = SysMgmtGraph()
    from .nodes.mgmt_understand import understand_requirement, assess_impact_scope, classify_risk_level
    from .nodes.mgmt_plan import generate_operation_plan
    from .nodes.mgmt_execute import execute_operation
    from .nodes.mgmt_verify import verify_execution, generate_reflection, handle_verification_failure, finalize_operation

    graph.add_node("understand", understand_requirement)
    graph.add_node("assess", classify_risk_level)
    graph.add_node("plan", generate_operation_plan)
    graph.add_node("execute", execute_operation)
    graph.add_node("verify", verify_execution)
    graph.add_node("reflect", generate_reflection)
    graph.add_node("rollback", handle_verification_failure)
    graph.add_node("complete", finalize_operation)

    graph.add_edge("understand", "assess")
    graph.add_edge("assess", "plan")
    graph.add_condition_edge("plan", route_by_risk_condition, {
        "ai_execute": "execute",
        "management_notify": "execute",
        "governance_approval": "execute",
    })
    graph.add_edge("execute", "verify")
    graph.add_condition_edge("verify", route_verify, {
        "complete": "complete",
        "rollback": "rollback",
    })
    graph.add_edge("rollback", "reflect")
    graph.add_edge("reflect", "complete")
    return graph

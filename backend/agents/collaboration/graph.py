from typing import Any, Callable
from .state import CollaborationState, create_initial_state


def needs_collaboration(state: CollaborationState) -> str:
    sub_tasks = state.get("sub_tasks", [])
    if len(sub_tasks) > 1:
        return "multi_agent"
    return "single_agent"


class CollaborationGraph:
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

    async def run(self, state: CollaborationState) -> CollaborationState:
        current = "decompose"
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


def create_default_graph() -> CollaborationGraph:
    graph = CollaborationGraph()
    from .nodes.task_decompose import decompose_task
    from .nodes.agent_match import match_assignments
    from .nodes.load_balance import migrate_agent_tasks
    from .nodes.collab_comm import create_session

    graph.add_node("decompose", decompose_task)
    graph.add_node("match", match_assignments)
    graph.add_node("load_balance", migrate_agent_tasks)
    graph.add_node("comm", create_session)
    graph.add_node("execute", lambda s: s)

    graph.add_edge("decompose", "match")
    graph.add_edge("match", "load_balance")
    graph.add_condition_edge("load_balance", needs_collaboration, {
        "multi_agent": "comm",
        "single_agent": "execute",
    })
    graph.add_edge("comm", "execute")
    return graph

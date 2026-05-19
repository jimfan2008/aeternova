from typing import Any


_agents: list[dict] = []


def _set_agents(agents: list[dict]) -> None:
    global _agents
    _agents = agents


async def match_agent_for_task(sub_task: dict, state: dict[str, Any]) -> str | None:
    required_cap = sub_task.get("required_capability", "")
    available = [a for a in _agents if a.get("status") == "启用"]
    if not available:
        return None
    capable = [a for a in available if not required_cap or required_cap in a.get("capabilities", [])]
    if not capable:
        return None
    capable.sort(key=lambda a: a.get("load", 0))
    return capable[0]["agent_id"]


async def match_assignments(state: dict[str, Any]) -> dict[str, Any]:
    sub_tasks = state.get("sub_tasks", [])
    assignments = {}
    agent_loads: dict[str, int] = {}
    for a in _agents:
        agent_loads[a["agent_id"]] = a.get("load", 0)
    for task in sub_tasks:
        agent = None
        capable = [a for a in _agents if a.get("status") == "启用"
                   and (not task.get("required_capability") or task["required_capability"] in a.get("capabilities", []))]
        if not capable:
            capable = [a for a in _agents if a.get("status") == "启用"]
        if capable:
            capable.sort(key=lambda a: (agent_loads.get(a["agent_id"], 0), -len(a.get("capabilities", []))))
            agent = capable[0]
            if agent:
                agent_loads[agent["agent_id"]] = agent_loads.get(agent["agent_id"], 0) + 1
                assignments[task["task_id"]] = agent["agent_id"]
    state["agent_assignments"] = assignments
    return state


async def handle_human_override(state: dict[str, Any], agent_id: str, task_id: str) -> dict[str, Any]:
    state["agent_assignments"][task_id] = agent_id
    return state


async def check_overload_threshold(agent_id: str, threshold: int = 5) -> dict:
    loads = {}
    for a in _agents:
        loads[a["agent_id"]] = a.get("load", 0)
    return {"overloaded": loads.get(agent_id, 0) > threshold, "current_load": loads.get(agent_id, 0)}

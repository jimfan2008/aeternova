from typing import Any


_agents: list[dict] = []


def _set_agents(agents: list[dict]) -> None:
    global _agents
    _agents = agents


async def migrate_task(task_id: str, from_agent: str, state: dict[str, Any]) -> dict:
    available = [a for a in _agents if a["agent_id"] != from_agent and a.get("status") == "启用"]
    if not available:
        return {"migrated": False, "reason": "无可用的备用Agent", "queued": True}
    available.sort(key=lambda a: a.get("load", 0))
    to_agent = available[0]
    return {"migrated": True, "from_agent": from_agent, "to_agent": to_agent["agent_id"], "queued": False}


async def migrate_agent_tasks(agent_id: str, state: dict[str, Any]) -> dict:
    assignments = state.get("agent_assignments", {})
    migrated = 0
    for task_id, assigned in list(assignments.items()):
        if assigned == agent_id:
            result = await migrate_task(task_id, agent_id, state)
            if result["migrated"]:
                assignments[task_id] = result["to_agent"]
                migrated += 1
            elif result.get("queued"):
                assignments.pop(task_id, None)
    return {"migrated": migrated, "notified": True, "status": "completed"}


async def find_standby_agent(agent_id: str) -> dict:
    available = [a for a in _agents if a["agent_id"] != agent_id and a.get("status") == "启用"]
    if not available:
        return {"found": False, "agent_id": None}
    available.sort(key=lambda a: a.get("load", 0))
    return {"found": True, "agent_id": available[0]["agent_id"], "load": available[0].get("load", 0)}


async def log_migration(audit_entry: dict) -> None:
    pass

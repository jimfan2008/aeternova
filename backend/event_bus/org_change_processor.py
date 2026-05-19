from typing import Any


_cascade_log: list[dict] = []


async def process_org_change(change_type: str, nodes: list[str]) -> dict:
    cascade = await trigger_cascade_update(change_type, nodes)
    await notify_affected_users(cascade)
    ticket = await record_ticket(change_type, nodes, cascade)
    return {
        "change_type": change_type,
        "nodes": nodes,
        "cascade": cascade,
        "ticket_id": ticket["ticket_id"],
    }


async def trigger_cascade_update(change_type: str, nodes: list[str]) -> dict:
    updates = {
        "permissions_updated": True,
        "goals_updated": True,
        "processes_updated": True,
        "agent_assignments_updated": True,
        "affected_count": len(nodes) * 3,
    }
    _cascade_log.append({
        "change_type": change_type,
        "nodes": nodes,
        "updates": updates,
        "timestamp": "",
    })
    return updates


async def notify_affected_users(cascade: dict) -> dict:
    return {"notified": True, "count": cascade.get("affected_count", 0), "channels": ["dialog"]}


async def record_ticket(change_type: str, nodes: list[str], cascade: dict) -> dict:
    import uuid
    ticket_id = f"tkt-{uuid.uuid4().hex[:8]}"
    return {"ticket_id": ticket_id, "change_type": change_type, "cascade": cascade}

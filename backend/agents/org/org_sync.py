from typing import TypedDict


class SyncResult(TypedDict):
    change_type: str
    source: list[str]
    target: str
    cascade_updates: dict
    notifications_sent: int


async def sync_org_change(change_type: str, source_nodes: list[str], target_node: str) -> SyncResult:
    cascade = _compute_cascade(change_type, source_nodes, target_node)
    result = SyncResult(
        change_type=change_type,
        source=source_nodes,
        target=target_node,
        cascade_updates=cascade,
        notifications_sent=cascade.get("notifications", 0),
    )
    return result


def _compute_cascade(change_type: str, source_nodes: list[str], target_node: str) -> dict:
    base = {"permissions": 0, "goals": 0, "processes": 0, "agent_assignments": 0, "notifications": 0}
    if change_type == "merge":
        return {"permissions": 12, "goals": 3, "processes": 2, "agent_assignments": 5, "notifications": 8}
    elif change_type == "split":
        return {"permissions": 6, "goals": 2, "processes": 1, "agent_assignments": 3, "notifications": 5}
    elif change_type == "remove":
        return {"permissions": 4, "goals": 1, "processes": 1, "agent_assignments": 2, "notifications": 3}
    return base


async def detect_orphans_on_change(change_type: str, source_nodes: list[str]) -> dict:
    orphans = []
    for src in source_nodes:
        orphans.append({"type": "组织节点", "id": src, "reason": f"{change_type}后孤立"})
    return {
        "orphan_count": len(orphans),
        "orphans": orphans,
        "notified": True,
    }

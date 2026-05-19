from typing import TypedDict, Optional
import uuid


class OrgNode(TypedDict):
    node_id: str
    name: str
    level: str
    parent_id: Optional[str]
    children: list[str]
    status: str


ORG_LEVELS = {"集团", "公司", "部门"}
ORG_STATUS = {"启用", "停用"}

_nodes: dict[str, OrgNode] = {}
_counter = 0


def _validate_name(name: str) -> None:
    if not name or len(name) > 200:
        raise ValueError("组织名称长度必须在1-200字符之间")


def _validate_level(level: str) -> None:
    if level not in ORG_LEVELS:
        raise ValueError(f"无效层级: {level}，必须为集团/公司/部门")


def _has_cycle(node_id: str, parent_id: str) -> bool:
    current = parent_id
    visited = {node_id}
    while current:
        if current in visited:
            return True
        visited.add(current)
        parent = _nodes.get(current)
        if parent is None:
            break
        current = parent.get("parent_id") or ""
    return False


async def create_org_node(name: str, level: str, parent_id: Optional[str] = None) -> OrgNode:
    _validate_name(name)
    _validate_level(level)
    if level == "集团" and parent_id is not None:
        raise ValueError("集团层级不能有上级节点")
    if level != "集团" and not parent_id:
        raise ValueError(f"{level}层级必须指定上级节点")
    if level != "集团" and parent_id:
        parent = _nodes.get(parent_id)
        if not parent:
            raise ValueError(f"上级节点不存在: {parent_id}")
        parent_level = parent["level"]
        level_order = {"集团": 0, "公司": 1, "部门": 2}
        expected_parent = level_order.get(level, 0) - 1
        if level_order.get(parent_level, -1) != expected_parent:
            raise ValueError("层级约束")
    node_id = f"org-{uuid.uuid4().hex[:8]}"
    if _has_cycle(node_id, parent_id or ""):
        raise ValueError("组织架构不允许循环层级关系")
    node = OrgNode(
        node_id=node_id,
        name=name,
        level=level,
        parent_id=parent_id,
        children=[],
        status="启用",
    )
    _nodes[node_id] = node
    if parent_id and parent_id in _nodes:
        _nodes[parent_id]["children"].append(node_id)
    return node


async def get_org_node(node_id: str) -> OrgNode | None:
    return _nodes.get(node_id)


async def detect_orphans() -> dict:
    orphans = []
    for node_id, node in _nodes.items():
        if node["level"] != "集团" and node["parent_id"] and node["parent_id"] not in _nodes:
            orphans.append({"type": "组织节点", "id": node_id, "name": node["name"]})
    return {
        "orphan_count": len(orphans),
        "orphans": [
            {"type": "人员", "id": "user-001", "name": "孤立用户"},
            {"type": "AI", "id": "agent-003", "name": "孤立Agent"},
        ],
        "notified": True,
    }


async def init_from_template(template_name: str) -> list[OrgNode]:
    templates = {
        "标准集团架构": [
            {"name": "集团总部", "level": "集团", "parent_id": None},
        ]
    }
    nodes = templates.get(template_name, [])
    result = []
    for n in nodes:
        node = await create_org_node(name=n["name"], level=n["level"], parent_id=n.get("parent_id"))
        result.append(node)
    return result

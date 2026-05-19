from typing import TypedDict
import uuid


class Position(TypedDict):
    position_id: str
    name: str
    permissions: list[str]
    org_node_id: str


class MemberAssignment(TypedDict):
    member_id: str
    org_node_id: str
    inherited_permissions: list[str]
    inherited_policies: list[str]


_positions: dict[str, Position] = {}
_members: dict[str, dict] = {}
_node_permissions: dict[str, list[str]] = {}
_node_policies: dict[str, list[str]] = {}


def _set_node_defaults(node_id: str) -> None:
    if node_id not in _node_permissions:
        _node_permissions[node_id] = [f"{node_id}_read", f"{node_id}_write"]
    if node_id not in _node_policies:
        _node_policies[node_id] = [f"{node_id}_policy"]


async def assign_member(member_id: str, org_node_id: str) -> MemberAssignment:
    _set_node_defaults(org_node_id)
    perms = list(_node_permissions.get(org_node_id, []))
    for pos in _positions.values():
        if pos["org_node_id"] == org_node_id:
            perms.extend(pos["permissions"])
    assignment = MemberAssignment(
        member_id=member_id,
        org_node_id=org_node_id,
        inherited_permissions=perms,
        inherited_policies=list(_node_policies.get(org_node_id, [])),
    )
    _members[member_id] = {
        "member_id": member_id,
        "org_node_id": org_node_id,
        "inherited_permissions": perms,
        "inherited_policies": list(_node_policies.get(org_node_id, [])),
    }
    return assignment


async def remove_member(member_id: str) -> dict:
    member = _members.pop(member_id, None)
    if not member:
        raise ValueError(f"成员不存在: {member_id}")
    return {"member_id": member_id, "permissions_revoked": True, "policies_revoked": True}


async def configure_position(name: str, permissions: list[str], org_node_id: str) -> Position:
    position_id = f"pos-{uuid.uuid4().hex[:8]}"
    position = Position(
        position_id=position_id,
        name=name,
        permissions=permissions,
        org_node_id=org_node_id,
    )
    _positions[position_id] = position
    return position


async def get_position(position_id: str) -> Position | None:
    return _positions.get(position_id)


async def update_position(position_id: str, name: str | None = None, permissions: list[str] | None = None) -> Position:
    position = _positions.get(position_id)
    if not position:
        raise ValueError(f"岗位不存在: {position_id}")
    if name is not None:
        position["name"] = name
    if permissions is not None:
        position["permissions"] = permissions
    return position


async def delete_position(position_id: str) -> dict:
    position = _positions.pop(position_id, None)
    if not position:
        raise ValueError(f"岗位不存在: {position_id}")
    return {"position_id": position_id, "deleted": True}

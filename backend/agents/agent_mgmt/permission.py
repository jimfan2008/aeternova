from typing import TypedDict


class PermissionResult(TypedDict):
    allowed: bool
    reason: str
    audit_logged: bool


_level_scopes = {
    "集团": {"type": "group", "scope_label": "全集团"},
    "公司": {"type": "company", "scope_label": "本公司"},
    "部门": {"type": "department", "scope_label": "本部门"},
}

_permissions_by_level = {
    "集团": ["group_read", "group_write", "admin_all"],
    "公司": ["company_read", "company_write"],
    "部门": ["dept_read", "dept_write"],
}

_agent_assignments: dict[str, dict] = {}


def _set_agent_assignment(agent_id: str, level: str, scope: list[str]) -> None:
    _agent_assignments[agent_id] = {"level": level, "scope": scope}


async def assign_permission(agent_id: str, level: str) -> dict:
    scope_info = _level_scopes.get(level, {})
    base_perms = _permissions_by_level.get(level, [])
    scope = [scope_info.get("scope_label", "")]
    _agent_assignments[agent_id] = {"level": level, "scope": scope}
    return {
        "agent_id": agent_id,
        "level": level,
        "scope": scope,
        "permissions": base_perms,
    }


async def check_permission(agent_id: str, target_data: str = "", operation: str = "", target_company: str = "") -> PermissionResult:
    assignment = _agent_assignments.get(agent_id)
    if not assignment:
        return PermissionResult(allowed=False, reason="未分配权限", audit_logged=True)
    scope = assignment.get("scope", [])
    if target_company and target_company not in str(scope):
        return PermissionResult(allowed=False, reason="超出操作范围", audit_logged=True)
    if target_data and target_data not in str(scope) and assignment.get("level") != "集团":
        return PermissionResult(allowed=False, reason="越级操作", audit_logged=True)
    return PermissionResult(allowed=True, reason="权限范围内", audit_logged=False)


async def get_level_scope(agent_id: str) -> dict:
    assignment = _agent_assignments.get(agent_id)
    if not assignment:
        return {"level": None, "scope": []}
    return assignment

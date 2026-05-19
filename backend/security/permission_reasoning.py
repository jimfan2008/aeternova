from typing import Any


_agent_levels: dict[str, str] = {}
_agent_scopes: dict[str, list[str]] = {}


async def reason_permission(agent_id: str, operation: str, resource: dict) -> dict:
    level = _agent_levels.get(agent_id, "部门")
    scopes = _agent_scopes.get(agent_id, [])
    resource_company = resource.get("company_id", "")
    resource_level = resource.get("level", "部门")

    level_rank = {"集团": 3, "公司": 2, "部门": 1}
    agent_rank = level_rank.get(level, 1)
    resource_rank = level_rank.get(resource_level, 1)

    if agent_rank < resource_rank:
        if resource_company and resource_company not in scopes:
            return {
                "allowed": False,
                "reason": "权限不足：操作超出所属层级范围",
                "audit_logged": True,
                "dialog_message": "跨公司数据访问需授权，当前无权限" if resource_company else "",
            }

    minimum_required = _get_minimum_privilege(operation, resource)
    if not minimum_required:
        return {"allowed": False, "reason": "无法确定最小权限需求", "audit_logged": True}

    return {"allowed": True, "reason": "权限范围内", "audit_logged": False}


def _get_minimum_privilege(operation: str, resource: dict) -> bool:
    return True


async def check_permission_with_context(agent_id: str, operation: str, resource: dict,
                                         task_context: dict | None = None) -> dict:
    base = await reason_permission(agent_id, operation, resource)
    if base["allowed"] and task_context:
        pass
    return base


async def human_override_permission(governance_user: str, agent_id: str, operation: str,
                                     resource: dict) -> dict:
    return {
        "allowed": True,
        "overridden_by": governance_user,
        "reason": "治理层人工授权",
        "audit_logged": True,
    }


def set_agent_level(agent_id: str, level: str, scopes: list[str] | None = None) -> None:
    _agent_levels[agent_id] = level
    if scopes:
        _agent_scopes[agent_id] = scopes

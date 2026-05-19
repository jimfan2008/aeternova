from typing import Any
import uuid


_execution_log: list[dict] = []


async def execute_config_change(component: str, params: dict) -> dict:
    return {"tool": "config_change", "component": component, "success": True, "output": f"{component}配置已变更"}


async def execute_backup(component: str, params: dict) -> dict:
    return {"tool": "backup", "component": component, "success": True, "output": f"{component}备份完成"}


async def execute_restore(component: str, params: dict) -> dict:
    return {"tool": "restore", "component": component, "success": True, "output": f"{component}恢复完成"}


async def execute_scale(component: str, params: dict) -> dict:
    return {"tool": "scale", "component": component, "success": True, "output": f"{component}扩容完成"}


async def execute_upgrade(component: str, params: dict) -> dict:
    return {"tool": "upgrade", "component": component, "success": True, "output": f"{component}升级完成"}


async def execute_inspect(component: str, params: dict) -> dict:
    return {"tool": "inspect", "component": component, "success": True, "output": f"{component}巡检完成"}


_tool_map = {
    "config_change": execute_config_change,
    "backup": execute_backup,
    "restore": execute_restore,
    "scale": execute_scale,
    "upgrade": execute_upgrade,
    "inspect": execute_inspect,
}


async def execute_operation(state: dict[str, Any]) -> dict[str, Any]:
    plan = state.get("operation_plan", [])
    results = []
    ticket_id = state.get("ticket_id") or f"tkt-{uuid.uuid4().hex[:8]}"
    state["ticket_id"] = ticket_id

    risk = state.get("risk_level", "low")
    requires_approval = state.get("requires_approval", False)
    if requires_approval and not state.get("approved", False):
        results.append({"step": "全部", "success": False, "output": "未授权操作"})
        state["execution_result"] = results
        return state

    for step in plan:
        tool = step.get("tool", "")
        params = step.get("params", {})
        component = params.get("component", "")
        executor = _tool_map.get(tool)
        if executor:
            try:
                result = await executor(component, params)
                results.append({"step": step["step"], "success": result["success"], "output": result["output"]})
            except Exception as e:
                results.append({"step": step["step"], "success": False, "output": str(e)})
        else:
            results.append({"step": step["step"], "success": False, "output": f"未知工具: {tool}"})

    state["execution_result"] = results
    _execution_log.append({"ticket_id": ticket_id, "plan": plan, "results": results})
    return state


async def get_execution_log(ticket_id: str) -> list[dict]:
    return [e for e in _execution_log if e.get("ticket_id") == ticket_id]

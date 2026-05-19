from typing import Any


async def generate_operation_plan(state: dict[str, Any]) -> dict[str, Any]:
    operation = state.get("operation", "巡检")
    target = state.get("target_component", "system")
    steps = _get_steps_for_operation(operation, target)
    state["operation_plan"] = steps
    state["estimated_duration"] = "10min"
    return state


def _get_steps_for_operation(operation: str, target: str) -> list[dict]:
    step_templates = {
        "配置变更": [
            {"step": f"备份{target}当前配置", "tool": "backup", "params": {"component": target}},
            {"step": f"应用新配置到{target}", "tool": "config_change", "params": {"component": target}},
            {"step": f"验证{target}配置生效", "tool": "inspect", "params": {"component": target}},
        ],
        "备份": [
            {"step": f"锁定{target}写入", "tool": "config_change", "params": {"component": target, "action": "lock"}},
            {"step": f"执行{target}全量备份", "tool": "backup", "params": {"component": target, "type": "full"}},
            {"step": f"验证备份完整性", "tool": "inspect", "params": {"component": target, "check": "backup"}},
        ],
        "恢复": [
            {"step": f"停止{target}服务", "tool": "config_change", "params": {"component": target, "action": "stop"}},
            {"step": f"从备份恢复{target}", "tool": "restore", "params": {"component": target}},
            {"step": f"启动{target}并验证", "tool": "inspect", "params": {"component": target}},
        ],
        "扩容": [
            {"step": f"评估{target}当前资源使用", "tool": "inspect", "params": {"component": target}},
            {"step": f"执行{target}扩容", "tool": "scale", "params": {"component": target}},
            {"step": f"验证{target}扩容结果", "tool": "inspect", "params": {"component": target}},
        ],
        "升级": [
            {"step": f"备份{target}当前版本", "tool": "backup", "params": {"component": target}},
            {"step": f"灰度升级{target}", "tool": "upgrade", "params": {"component": target, "mode": "canary"}},
            {"step": f"验证{target}升级结果", "tool": "inspect", "params": {"component": target}},
        ],
        "巡检": [
            {"step": f"检查{target}运行状态", "tool": "inspect", "params": {"component": target}},
            {"step": f"检查{target}资源使用", "tool": "inspect", "params": {"component": target, "type": "resources"}},
            {"step": f"生成{target}诊断报告", "tool": "inspect", "params": {"component": target, "type": "report"}},
        ],
    }
    return step_templates.get(operation, [
        {"step": f"执行{target}操作", "tool": "inspect", "params": {"component": target}},
    ])


async def route_by_risk(state: dict[str, Any]) -> str:
    risk = state.get("risk_level", "low")
    if risk == "high":
        return "governance_approval"
    elif risk == "medium":
        return "management_notification"
    return "ai_autonomous"

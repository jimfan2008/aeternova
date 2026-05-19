from typing import Any


async def understand_requirement(state: dict[str, Any]) -> dict[str, Any]:
    operation = state.get("operation", "")
    target = state.get("target_component", "")
    if not operation:
        operation = "巡检"
    if not target:
        target = "system"
    state["operation"] = operation
    state["target_component"] = target
    return state


async def assess_impact_scope(state: dict[str, Any]) -> dict[str, Any]:
    state["impact_scope"] = {
        "affected_components": [state.get("target_component", "")],
        "affected_users": [],
        "downtime_estimate": "0-5min",
    }
    return state


async def classify_risk_level(state: dict[str, Any]) -> dict[str, Any]:
    operation = state.get("operation", "")
    risk_map = {
        "配置变更": "medium",
        "备份": "low",
        "恢复": "high",
        "扩容": "medium",
        "升级": "high",
        "巡检": "low",
    }
    risk = risk_map.get(operation, "low")
    state["risk_level"] = risk
    return state


async def determine_approval_requirement(state: dict[str, Any]) -> dict[str, Any]:
    risk = state.get("risk_level", "low")
    if risk == "high":
        state["requires_approval"] = True
        state["requires_notification"] = True
    elif risk == "medium":
        state["requires_approval"] = False
        state["requires_notification"] = True
    else:
        state["requires_approval"] = False
        state["requires_notification"] = False
    return state

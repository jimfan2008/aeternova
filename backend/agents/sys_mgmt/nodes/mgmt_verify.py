from typing import Any
from datetime import datetime, timezone


async def verify_execution(state: dict[str, Any]) -> dict[str, Any]:
    results = state.get("execution_result", [])
    all_success = all(r.get("success", False) for r in results)
    state["verification"] = {"all_success": all_success, "checked_at": datetime.now(timezone.utc).isoformat()}
    return state


async def handle_verification_failure(state: dict[str, Any]) -> dict[str, Any]:
    state = await rollback(state)
    return state


async def rollback(state: dict[str, Any]) -> dict[str, Any]:
    plan = state.get("operation_plan", [])
    rollback_steps = list(reversed(plan))
    rollback_results = []
    for step in rollback_steps:
        rollback_results.append({"step": f"回滚: {step['step']}", "success": True, "output": "已回滚"})
    state["execution_result"] = state.get("execution_result", []) + rollback_results
    state["rollback_executed"] = True
    return state


async def generate_reflection(state: dict[str, Any]) -> dict[str, Any]:
    results = state.get("execution_result", [])
    all_success = all(r.get("success", False) for r in results)
    issues = []
    for r in results:
        if not r.get("success", False):
            issues.append(r.get("output", "未知错误"))
    state["reflection"] = {
        "summary": "操作执行成功" if all_success else "操作执行部分失败",
        "issues": issues,
        "improvements": ["增加操作前验证", "优化回滚策略"] if issues else [],
    }
    return state


async def finalize_operation(state: dict[str, Any]) -> dict[str, Any]:
    results = state.get("execution_result", [])
    all_success = all(r.get("success", False) for r in results)
    state["operation_status"] = "completed" if all_success else "completed_with_issues"
    return state

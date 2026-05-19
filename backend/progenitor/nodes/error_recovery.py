import logging

from backend.progenitor.state import ProgenitorState
from backend.tools import sys_install, notify_user

logger = logging.getLogger(__name__)


async def error_recovery(state: ProgenitorState) -> ProgenitorState:
    errors = state.get("bootstrap_errors", [])

    llm = _get_llm()
    if llm:
        from langchain_core.messages import SystemMessage, HumanMessage
        import json

        try:
            system_prompt = SystemMessage(
                content="你是Aeternova始祖数字员工的错误恢复助手。分析冷启动错误，推理最佳恢复策略。"
                "对于每个错误，决定: 1)是否可自动恢复 2)恢复方法 3)是否需要通知人类。"
                "返回JSON: {\"recovery_plan\": [{\"error\": str, \"recoverable\": bool, \"method\": str, \"notify_human\": bool}], \"overall_strategy\": str}"
            )
            human_input = HumanMessage(content=f"当前错误: {json.dumps(errors, ensure_ascii=False, default=str)}")
            response = await llm.ainvoke([system_prompt, human_input])
            plan = json.loads(response.content)

            for recovery in plan.get("recovery_plan", []):
                if recovery.get("recoverable") and recovery.get("method") == "retry_install":
                    result = await sys_install()
                    if result:
                        for error in errors:
                            if error.get("error", "").startswith(recovery.get("error", "")):
                                error["attempts"] = error.get("attempts", 0) + 1
                                error["max_attempts"] = 3

                if recovery.get("notify_human"):
                    await notify_user(
                        content=f"冷启动错误: {recovery.get('error', 'Unknown')}",
                        level="governance", type="text",
                    )
        except Exception as e:
            logger.warning("LLM error recovery planning failed: %s", e)
            for error in errors:
                if error.get("recoverable"):
                    result = await sys_install()
                    if result:
                        error["attempts"] = error.get("attempts", 0) + 1
                        error["max_attempts"] = 3
                else:
                    await notify_user(
                        content=f"不可恢复错误: {error.get('error', 'Unknown')}",
                        level="governance", type="text",
                    )
    else:
        for error in errors:
            if error.get("recoverable"):
                result = await sys_install()
                if result:
                    error["attempts"] = error.get("attempts", 0) + 1
                    error["max_attempts"] = 3
            else:
                await notify_user(
                    content=f"不可恢复错误: {error.get('error', 'Unknown')}",
                    level="governance", type="text",
                )

    state["bootstrap_errors"] = [
        e for e in state.get("bootstrap_errors", [])
        if not e.get("recoverable") or e.get("attempts", 0) < e.get("max_attempts", 3)
    ]
    return state


def _get_llm():
    try:
        from backend.config import get_llm
        return get_llm()
    except Exception:
        return None

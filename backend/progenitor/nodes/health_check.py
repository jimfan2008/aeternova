import logging

from backend.progenitor.state import ProgenitorState
from backend.tools import sys_health_check, notify_user

logger = logging.getLogger(__name__)


async def health_check(state: ProgenitorState) -> ProgenitorState:
    result = await sys_health_check()

    if result["status"] == "healthy":
        await notify_user(content="系统已就绪！Aeternova冷启动完成。", type="text")
        state["phase"] = "就绪"

        llm = _get_llm()
        if llm:
            from langchain_core.messages import SystemMessage, HumanMessage
            import json

            try:
                system_prompt = SystemMessage(
                    content="你是Aeternova始祖数字员工。系统已就绪，向人类发送就绪通知，包含系统摘要和后续可用指令。"
                    "返回JSON: {\"summary\": str, \"available_commands\": [str]}"
                )
                config = state.get("init_config", {})
                created = state.get("created_agents", [])
                human_input = HumanMessage(
                    content=f"系统状态: healthy\n配置: {json.dumps(config, ensure_ascii=False, default=str)}\n已创建Agent: {created}"
                )
                response = await llm.ainvoke([system_prompt, human_input])
                summary_data = json.loads(response.content)
                await notify_user(content=summary_data.get("summary", "系统就绪"), type="text")
            except Exception as e:
                logger.warning("LLM health summary failed: %s", e)

    elif result["status"] == "critical":
        await notify_user(content="系统关键组件故障，请检查", type="text")
        state.setdefault("bootstrap_errors", []).append({
            "node": "health_check",
            "error": "Critical component failure",
            "recoverable": True,
        })
    elif result["status"] == "degraded":
        degraded_list = result.get("degraded", [])
        await notify_user(content=f"系统部分组件降级: {', '.join(degraded_list)}", type="text")

    return state


def _get_llm():
    try:
        from backend.config import get_llm
        return get_llm()
    except Exception:
        return None

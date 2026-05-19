import logging

from backend.progenitor.state import ProgenitorState
from backend.tools import sys_health_check

logger = logging.getLogger(__name__)


async def env_check(state: ProgenitorState) -> ProgenitorState:
    result = await sys_health_check()

    state["phase"] = "安装"

    llm = _get_llm()
    if llm:
        from langchain_core.messages import SystemMessage, HumanMessage
        import json

        system_prompt = SystemMessage(
            content="你是Aeternova始祖数字员工的环境检测助手。分析系统环境检测结果，判断哪些组件需要安装或修复。"
            "返回JSON: {\"analysis\": str, \"missing_components\": [str], \"recommendations\": [str]}"
        )
        human_input = HumanMessage(content=f"环境检测结果: {json.dumps(result, ensure_ascii=False, default=str)}")
        try:
            response = await llm.ainvoke([system_prompt, human_input])
            analysis = json.loads(response.content)
            state.setdefault("init_config", {})["env_analysis"] = analysis
        except Exception as e:
            logger.warning("LLM env analysis failed: %s", e)

    for component, info in result.get("components", {}).items():
        if info.get("healthy") is False and info.get("critical"):
            error_entry = {
                "node": "env_check",
                "error": f"{component}: {info.get('error', 'Unknown error')}",
                "recoverable": True,
            }
            state.setdefault("bootstrap_errors", []).append(error_entry)

    return state


def _get_llm():
    try:
        from backend.config import get_llm
        return get_llm()
    except Exception:
        return None

import logging

from backend.progenitor.state import ProgenitorState
from backend.tools import sys_install

logger = logging.getLogger(__name__)

MAX_RETRY = 3


async def dependency_install(state: ProgenitorState) -> ProgenitorState:
    missing = []
    for comp, info in state.get("install_progress", {}).items():
        if not info:
            missing.append(comp)

    if not missing:
        all_components = None
    else:
        all_components = missing

    retry_count = 0
    result = None
    while retry_count < MAX_RETRY:
        result = await sys_install(all_components)
        failures = {k: v for k, v in result.items() if v.get("status") == "failed"}
        if not failures:
            break
        retry_count += 1

    llm = _get_llm()
    if llm and result:
        from langchain_core.messages import SystemMessage, HumanMessage
        import json

        try:
            system_prompt = SystemMessage(
                content="你是Aeternova始祖数字员工的依赖安装助手。分析安装结果，判断是否需要调整安装策略。"
                "返回JSON: {\"strategy\": str, \"adjustments\": [str]}"
            )
            human_input = HumanMessage(content=f"安装结果: {json.dumps(result, ensure_ascii=False, default=str)}")
            response = await llm.ainvoke([system_prompt, human_input])
            analysis = json.loads(response.content)
            state.setdefault("init_config", {})["install_strategy"] = analysis
        except Exception as e:
            logger.warning("LLM install analysis failed: %s", e)

    for component, info in result.items():
        if info.get("status") == "failed":
            state.setdefault("bootstrap_errors", []).append({
                "node": "dependency_install",
                "error": f"{component}: {info.get('error', 'Install failed')}",
                "recoverable": retry_count < MAX_RETRY,
            })
    state["install_progress"] = {k: v.get("status") == "installed" for k, v in result.items() if isinstance(v, dict) and "status" in v}
    return state


def _get_llm():
    try:
        from backend.config import get_llm
        return get_llm()
    except Exception:
        return None

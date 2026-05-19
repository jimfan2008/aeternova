import logging

from backend.progenitor.state import ProgenitorState, SystemInitConfig
from backend.tools import sys_init_config

logger = logging.getLogger(__name__)

MAX_RETRY = 3


async def system_init(state: ProgenitorState) -> ProgenitorState:
    state["phase"] = "初始化"

    retry_count = 0
    result = None
    while retry_count < MAX_RETRY:
        result = await sys_init_config()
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
                content="你是Aeternova始祖数字员工的系统初始化助手。分析初始化结果，推理最优配置参数。"
                "返回JSON: {\"recommended_config\": {\"database\": {}, \"llm\": {}, \"knowledge\": {}, \"auth\": {}, \"system\": {}}, \"notes\": [str]}"
            )
            human_input = HumanMessage(content=f"初始化结果: {json.dumps(result, ensure_ascii=False, default=str)}")
            response = await llm.ainvoke([system_prompt, human_input])
            analysis = json.loads(response.content)
            recommended = analysis.get("recommended_config", {})
            for k, v in recommended.items():
                if k in result and result[k].get("status") == "ok":
                    result[k]["recommended"] = v
        except Exception as e:
            logger.warning("LLM init analysis failed: %s", e)

    for group, info in result.items():
        if info.get("status") == "failed":
            state.setdefault("bootstrap_errors", []).append({
                "node": "system_init",
                "error": f"{group}: {info.get('error', 'Init failed')}",
                "recoverable": retry_count < MAX_RETRY,
            })
    config: SystemInitConfig = {}
    for group, info in result.items():
        config[group] = info
    state["init_config"] = config
    return state


def _get_llm():
    try:
        from backend.config import get_llm
        return get_llm()
    except Exception:
        return None

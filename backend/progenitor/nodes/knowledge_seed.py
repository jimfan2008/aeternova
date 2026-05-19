import logging

from backend.progenitor.state import ProgenitorState
from backend.tools import sys_knowledge_seed

logger = logging.getLogger(__name__)


async def knowledge_seed(state: ProgenitorState) -> ProgenitorState:
    state["phase"] = "配置知识"

    llm = _get_llm()
    if llm:
        from langchain_core.messages import SystemMessage, HumanMessage
        import json

        try:
            system_prompt = SystemMessage(
                content="你是Aeternova始祖数字员工的知识入库助手。确定需要入库的种子知识清单，"
                "确保所有系统配置、元数据、业务规则以AI可懂三重表示（语义+结构化+图谱）写入知识库。"
                "返回JSON: {\"seed_plan\": [{\"title\": str, \"category\": str, \"priority\": str}], \"notes\": [str]}"
            )
            init_config = state.get("init_config", {})
            human_input = HumanMessage(content=f"当前初始化配置: {json.dumps(init_config, ensure_ascii=False, default=str)}")
            response = await llm.ainvoke([system_prompt, human_input])
            analysis = json.loads(response.content)
            state.setdefault("init_config", {})["seed_plan"] = analysis.get("seed_plan", [])
        except Exception as e:
            logger.warning("LLM knowledge seed planning failed: %s", e)

    result = await sys_knowledge_seed()
    for store, info in result.items():
        if store.startswith("_"):
            continue
        if info.get("status") in ("failed",):
            state.setdefault("bootstrap_errors", []).append({
                "node": "knowledge_seed",
                "error": f"{store}: {info.get('error', 'Seed failed')}",
                "recoverable": info.get("status") != "failed",
            })
    status = {}
    for store in ("milvus", "neo4j", "pg"):
        if store in result:
            status[store] = result[store]
    state["system_knowledge_status"] = status
    return state


def _get_llm():
    try:
        from backend.config import get_llm
        return get_llm()
    except Exception:
        return None

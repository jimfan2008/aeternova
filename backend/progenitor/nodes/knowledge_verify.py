import logging

from backend.progenitor.state import ProgenitorState
from backend.knowledge.knowledge_service import KnowledgeService

logger = logging.getLogger(__name__)


async def knowledge_verify(state: ProgenitorState) -> ProgenitorState:
    verify_results = {}

    try:
        from backend.infrastructure.connections import get_milvus, get_neo4j, get_pg_session
        service = KnowledgeService(
            vector_search=get_milvus(),
            graph_builder=get_neo4j(),
            pg_pool=get_pg_session,
        )
    except Exception:
        service = KnowledgeService()

    test_queries = [
        ("系统配置规则", "集团"),
        ("AI数字员工管理规则", "集团"),
        ("知识库分级规则", "集团"),
        ("工单管理规则", "集团"),
    ]

    for query, level in test_queries:
        try:
            results = service._store
            found = any(query in item.get("title", "") for item in results.values())
            verify_results[f"query:{query}"] = {"status": "ok" if found else "not_found", "level": level}
        except Exception as e:
            verify_results[f"query:{query}"] = {"status": "failed", "error": str(e)}

    llm = _get_llm()
    if llm:
        from langchain_core.messages import SystemMessage, HumanMessage
        import json

        try:
            system_prompt = SystemMessage(
                content="你是Aeternova始祖数字员工的知识验证助手。分析知识验证结果，判断种子知识是否可通过RAG+KG正确检索，给出改进建议。"
                "返回JSON: {\"verified\": bool, \"issues\": [str], \"recommendations\": [str]}"
            )
            human_input = HumanMessage(content=f"验证结果: {json.dumps(verify_results, ensure_ascii=False, default=str)}")
            response = await llm.ainvoke([system_prompt, human_input])
            analysis = json.loads(response.content)
            if not analysis.get("verified", True):
                for issue in analysis.get("issues", []):
                    state.setdefault("bootstrap_errors", []).append({
                        "node": "knowledge_verify",
                        "error": issue,
                        "recoverable": True,
                    })
        except Exception as e:
            logger.warning("LLM knowledge verify analysis failed: %s", e)

    for path, info in verify_results.items():
        if info.get("status") in ("failed",):
            state.setdefault("bootstrap_errors", []).append({
                "node": "knowledge_verify",
                "error": f"{path}: {info.get('error', 'Verify failed')}",
                "recoverable": True,
            })
    state["system_knowledge_status"] = verify_results
    return state


def _get_llm():
    try:
        from backend.config import get_llm
        return get_llm()
    except Exception:
        return None

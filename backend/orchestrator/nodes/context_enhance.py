from orchestrator.master_state import MasterState, Document, Triple


async def context_enhance(state: MasterState) -> MasterState:
    user_input = state.get("user_input", "")
    intent = state.get("intent", {})
    entities = state.get("entities", [])

    rag_results = await _rag_search(user_input, intent.get("type", ""), entities)
    kg_results = await _kg_search(entities, intent.get("type", ""))

    fused_context = await _llm_fuse_context(user_input, rag_results, kg_results)

    state["rag_results"] = [Document(**r) for r in rag_results]
    state["kg_results"] = [Triple(**r) for r in kg_results]
    state["fused_context"] = fused_context

    return state


async def _rag_search(query: str, intent_type: str, entities: list[dict]) -> list[dict]:
    from langchain_core.language_models.chat_models import BaseChatModel
    from langchain_core.messages import HumanMessage, SystemMessage
    import json

    llm = _get_llm()
    prompt = SystemMessage(
        content=f"根据用户查询，生成相关的语义检索文档。返回JSON数组: "
        f"[{{\"id\": str, \"content\": str, \"score\": float, \"source\": str}}]"
    )
    response = await llm.ainvoke([prompt, HumanMessage(content=f"查询: {query}, 意图: {intent_type}")])

    try:
        return json.loads(response.content) if isinstance(response.content, str) else []
    except (json.JSONDecodeError, TypeError, AttributeError):
        return []


async def _kg_search(entities: list[dict], intent_type: str) -> list[dict]:
    from langchain_core.language_models.chat_models import BaseChatModel
    from langchain_core.messages import HumanMessage, SystemMessage
    import json

    llm = _get_llm()
    entities_str = json.dumps(entities, ensure_ascii=False)
    prompt = SystemMessage(
        content=f"根据实体进行知识图谱推理，返回三元组列表。返回JSON数组: "
        f"[{{\"subject\": str, \"predicate\": str, \"obj\": str}}]"
    )
    response = await llm.ainvoke([prompt, HumanMessage(content=f"实体: {entities_str}, 意图: {intent_type}")])

    try:
        return json.loads(response.content) if isinstance(response.content, str) else []
    except (json.JSONDecodeError, TypeError, AttributeError):
        return []


async def _llm_fuse_context(query: str, rag_results: list[dict], kg_results: list[dict]) -> str:
    from langchain_core.language_models.chat_models import BaseChatModel
    from langchain_core.messages import HumanMessage, SystemMessage
    import json

    llm = _get_llm()
    prompt = SystemMessage(
        content=f"融合RAG语义检索结果和知识图谱推理结果，生成一段连贯的增强上下文。"
    )
    rag_str = json.dumps(rag_results, ensure_ascii=False)
    kg_str = json.dumps(kg_results, ensure_ascii=False)
    response = await llm.ainvoke([prompt, HumanMessage(content=f"用户查询: {query}\nRAG结果: {rag_str}\nKG结果: {kg_str}")])
    return response.content if hasattr(response, "content") else str(response)


_llm_instance: BaseChatModel | None = None


def _get_llm() -> BaseChatModel:
    global _llm_instance
    if _llm_instance is None:
        from langchain_openai import ChatOpenAI
        _llm_instance = ChatOpenAI(model="gpt-4o", temperature=0)
    return _llm_instance

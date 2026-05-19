from orchestrator.master_state import MasterState, Action


async def execution_planning(state: MasterState) -> MasterState:
    user_input = state.get("user_input", "")
    intent = state.get("intent", {})
    entities = state.get("entities", [])
    fused_context = state.get("fused_context", "")

    plan = await _llm_generate_plan(
        user_input=user_input,
        intent_type=intent.get("type", ""),
        intent_desc=intent.get("description", ""),
        entities=entities,
        context=fused_context,
    )

    state["execution_plan"] = [Action(**step) for step in plan]

    return state


async def _llm_generate_plan(
    user_input: str,
    intent_type: str,
    intent_desc: str,
    entities: list[dict],
    context: str,
) -> list[dict]:
    from langchain_core.language_models.chat_models import BaseChatModel
    from langchain_core.messages import HumanMessage, SystemMessage
    import json

    llm = _get_llm()
    prompt = SystemMessage(
        content="你是一个执行规划专家。根据用户意图和上下文，生成多步执行计划。\n"
        "每一步包含: step序号, name动作名, subgraph子图名, tool工具名, params参数, status状态\n"
        "返回JSON数组格式."
    )
    entities_str = json.dumps(entities, ensure_ascii=False)
    response = await llm.ainvoke(
        [prompt, HumanMessage(
            content=f"用户输入: {user_input}\n意图类型: {intent_type}\n意图描述: {intent_desc}\n"
            f"实体: {entities_str}\n上下文: {context[:2000]}"
        )]
    )

    try:
        return json.loads(response.content)
    except (json.JSONDecodeError, TypeError, AttributeError):
        return [{"step": 1, "name": "default_action", "subgraph": "", "tool": "", "params": {}, "status": "pending"}]


_llm_instance: BaseChatModel | None = None


def _get_llm() -> BaseChatModel:
    global _llm_instance
    if _llm_instance is None:
        from langchain_openai import ChatOpenAI
        _llm_instance = ChatOpenAI(model="gpt-4o", temperature=0)
    return _llm_instance

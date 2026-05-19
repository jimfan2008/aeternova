import json

from orchestrator.master_state import MasterState


async def agent_dispatch(state: MasterState) -> MasterState:
    execution_plan = state.get("execution_plan", [])
    intent = state.get("intent", {})
    entities = state.get("entities", [])

    dispatch_result = await _llm_select_agent(
        plan=execution_plan,
        intent_type=intent.get("type", ""),
        entities=entities,
    )

    agent_id = dispatch_result.get("agent_id", "default-agent")
    assignments = dispatch_result.get("assignments", {})

    state["agent_id"] = agent_id

    for action in execution_plan:
        action_name = action.get("name", "")
        if action_name in assignments:
            action["assigned_agent"] = assignments[action_name]

    state["execution_plan"] = execution_plan

    return state


async def _llm_select_agent(plan: list[dict], intent_type: str, entities: list[dict]) -> dict:
    from langchain_core.language_models.chat_models import BaseChatModel
    from langchain_core.messages import HumanMessage, SystemMessage

    llm = _get_llm()
    plan_str = json.dumps(plan, ensure_ascii=False)
    entities_str = json.dumps(entities, ensure_ascii=False)

    prompt = SystemMessage(
        content="你是一个Agent调度专家。根据执行计划和用户意图，选择最合适的AI Agent来执行任务。\n"
        "考虑因素: Agent能力匹配度、当前负载、历史表现。\n"
        "返回JSON: {\"agent_id\": str, \"assignments\": {action_name: agent_id}, \"reason\": str}"
    )
    response = await llm.ainvoke(
        [prompt, HumanMessage(content=f"执行计划: {plan_str}\n意图类型: {intent_type}\n实体: {entities_str}")]
    )

    try:
        return json.loads(response.content)
    except (json.JSONDecodeError, TypeError, AttributeError):
        return {"agent_id": "default-agent", "assignments": {}, "reason": "LLM解析失败，使用默认Agent"}


_llm_instance: BaseChatModel | None = None


def _get_llm() -> BaseChatModel:
    global _llm_instance
    if _llm_instance is None:
        from langchain_openai import ChatOpenAI
        _llm_instance = ChatOpenAI(model="gpt-4o", temperature=0)
    return _llm_instance

import json

from orchestrator.master_state import MasterState, Reflection


async def reflection(state: MasterState) -> MasterState:
    action_results = state.get("action_results", [])
    execution_plan = state.get("execution_plan", [])
    intent = state.get("intent", {})

    reflection_data = await _llm_generate_reflection(
        intent_desc=intent.get("description", ""),
        plan=execution_plan,
        results=action_results,
    )

    state["reflection"] = Reflection(
        success=reflection_data.get("success", False),
        lessons=reflection_data.get("lessons", []),
        improvements=reflection_data.get("improvements", []),
        issues=reflection_data.get("issues", []),
    )

    return state


async def _llm_generate_reflection(intent_desc: str, plan: list[dict], results: list[dict]) -> dict:
    from langchain_core.language_models.chat_models import BaseChatModel
    from langchain_core.messages import HumanMessage, SystemMessage

    llm = _get_llm()
    plan_str = json.dumps(plan, ensure_ascii=False)
    results_str = json.dumps(results, ensure_ascii=False)

    prompt = SystemMessage(
        content="你是一个反思学习专家。分析执行过程和结果，生成反思报告。\n"
        "返回JSON: {\"success\": bool, \"lessons\": [str], \"improvements\": [str], \"issues\": [str]}"
    )
    response = await llm.ainvoke(
        [prompt, HumanMessage(content=f"意图: {intent_desc}\n执行计划: {plan_str}\n执行结果: {results_str}")]
    )

    try:
        return json.loads(response.content)
    except (json.JSONDecodeError, TypeError, AttributeError):
        return {"success": True, "lessons": [], "improvements": [], "issues": []}


_llm_instance: BaseChatModel | None = None


def _get_llm() -> BaseChatModel:
    global _llm_instance
    if _llm_instance is None:
        from langchain_openai import ChatOpenAI
        _llm_instance = ChatOpenAI(model="gpt-4o", temperature=0)
    return _llm_instance

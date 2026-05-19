import json

from orchestrator.master_state import MasterState, Knowledge


async def distillation(state: MasterState) -> MasterState:
    reflection = state.get("reflection", {})
    action_results = state.get("action_results", [])
    intent = state.get("intent", {})
    user_input = state.get("user_input", "")

    knowledge_items = await _llm_distill_knowledge(
        user_input=user_input,
        intent_desc=intent.get("description", ""),
        results=action_results,
        lessons=reflection.get("lessons", []),
    )

    state["distilled_knowledge"] = [Knowledge(**k) for k in knowledge_items]

    return state


async def _llm_distill_knowledge(
    user_input: str,
    intent_desc: str,
    results: list[dict],
    lessons: list[str],
) -> list[dict]:
    from langchain_core.language_models.chat_models import BaseChatModel
    from langchain_core.messages import HumanMessage, SystemMessage

    llm = _get_llm()
    results_str = json.dumps(results, ensure_ascii=False)

    prompt = SystemMessage(
        content="你是一个知识蒸馏专家。从执行过程和结果中提炼可复用的知识条目。\n"
        "返回JSON数组: [{\"title\": str, \"content\": str, \"tags\": [str], \"source\": str}]"
    )
    response = await llm.ainvoke(
        [prompt, HumanMessage(
            content=f"用户输入: {user_input}\n意图: {intent_desc}\n"
            f"执行结果: {results_str}\n经验教训: {json.dumps(lessons, ensure_ascii=False)}"
        )]
    )

    try:
        return json.loads(response.content)
    except (json.JSONDecodeError, TypeError, AttributeError):
        return []


_llm_instance: BaseChatModel | None = None


def _get_llm() -> BaseChatModel:
    global _llm_instance
    if _llm_instance is None:
        from langchain_openai import ChatOpenAI
        _llm_instance = ChatOpenAI(model="gpt-4o", temperature=0)
    return _llm_instance

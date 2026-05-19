import json

from orchestrator.master_state import MasterState


async def result_fusion(state: MasterState) -> MasterState:
    action_results = state.get("action_results", [])
    user_input = state.get("user_input", "")
    intent = state.get("intent", {})

    fused = await _llm_fuse_results(
        user_input=user_input,
        intent_desc=intent.get("description", ""),
        results=action_results,
    )

    state["final_response"] = fused.get("response", "")
    state["intent"]["description"] = fused.get("summary", state["intent"].get("description", ""))

    return state


async def _llm_fuse_results(user_input: str, intent_desc: str, results: list[dict]) -> dict:
    from langchain_core.language_models.chat_models import BaseChatModel
    from langchain_core.messages import HumanMessage, SystemMessage

    llm = _get_llm()
    results_str = json.dumps(results, ensure_ascii=False)

    prompt = SystemMessage(
        content="你是一个结果融合专家。将多源执行结果融合为连贯的自然语言响应。\n"
        "返回JSON: {\"response\": str (完整回复), \"summary\": str (执行摘要)}"
    )
    response = await llm.ainvoke(
        [prompt, HumanMessage(content=f"用户输入: {user_input}\n意图: {intent_desc}\n执行结果: {results_str}")]
    )

    try:
        return json.loads(response.content)
    except (json.JSONDecodeError, TypeError, AttributeError):
        return {"response": "执行完成。", "summary": "执行完成。"}


_llm_instance: BaseChatModel | None = None


def _get_llm() -> BaseChatModel:
    global _llm_instance
    if _llm_instance is None:
        from langchain_openai import ChatOpenAI
        _llm_instance = ChatOpenAI(model="gpt-4o", temperature=0)
    return _llm_instance

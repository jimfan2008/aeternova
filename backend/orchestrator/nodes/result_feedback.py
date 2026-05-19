from orchestrator.master_state import MasterState


async def result_feedback(state: MasterState) -> MasterState:
    final_response = state.get("final_response", "")
    action_results = state.get("action_results", [])
    reflection = state.get("reflection", {})
    distilled = state.get("distilled_knowledge", [])

    feedback = await _llm_format_response(
        response=final_response,
        results=action_results,
        reflection=reflection,
        distilled=distilled,
    )

    state["final_response"] = feedback.get("text", final_response)

    dialog_id = state.get("dialog_id", "")
    if dialog_id:
        await _push_to_dialog(dialog_id, feedback)

    return state


async def _llm_format_response(
    response: str,
    results: list[dict],
    reflection: dict,
    distilled: list[dict],
) -> dict:
    from langchain_core.language_models.chat_models import BaseChatModel
    from langchain_core.messages import HumanMessage, SystemMessage
    import json

    llm = _get_llm()
    prompt = SystemMessage(
        content="生成面向用户友好的执行结果反馈。支持文本、图表、文件多种形式。\n"
        "返回JSON格式: {\"text\": str, \"type\": str (text/chart/file), \"data\": {}}"
    )
    response = await llm.ainvoke(
        [prompt, HumanMessage(content=f"执行结果: {response}\n详细结果: {json.dumps(results, ensure_ascii=False)}")]
    )

    try:
        return json.loads(response.content)
    except (json.JSONDecodeError, TypeError, AttributeError):
        return {"text": response, "type": "text", "data": {}}


async def _push_to_dialog(dialog_id: str, feedback: dict):
    pass


_llm_instance: BaseChatModel | None = None


def _get_llm() -> BaseChatModel:
    global _llm_instance
    if _llm_instance is None:
        from langchain_openai import ChatOpenAI
        _llm_instance = ChatOpenAI(model="gpt-4o", temperature=0)
    return _llm_instance

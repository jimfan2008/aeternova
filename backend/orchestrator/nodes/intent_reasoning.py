from typing import Any

from orchestrator.master_state import MasterState


async def intent_reasoning(state: MasterState) -> MasterState:
    intent = state.get("intent", {})
    user_input = state.get("user_input", "")
    confidence = state.get("confidence", 0.0)

    if confidence < 0.4:
        state["intent"]["description"] = "需要澄清: 置信度过低，无法推断用户意图"
        state["intent"]["confidence"] = confidence
        return state

    reasoning_result = await _llm_deep_reasoning(
        user_input=user_input,
        intent_type=intent.get("type", ""),
        intent_desc=intent.get("description", ""),
        entities=state.get("entities", []),
    )

    state["intent"]["description"] = reasoning_result.get("reasoned_description", intent.get("description", ""))
    state["intent"]["confidence"] = max(confidence, reasoning_result.get("refined_confidence", 0.0))

    if reasoning_result.get("needs_clarification", False):
        state["intent"]["description"] = f"需要澄清: {reasoning_result.get('clarification_question', '请详细描述您的需求')}"

    return state


async def _llm_deep_reasoning(
    user_input: str,
    intent_type: str,
    intent_desc: str,
    entities: list[dict],
) -> dict:
    from langchain_core.language_models.chat_models import BaseChatModel
    from langchain_core.messages import HumanMessage, SystemMessage
    import json

    llm = _get_llm()
    prompt = SystemMessage(
        content=f"你是一个深度意图推理专家。分析用户的指令，进行思维链(Chain-of-Thought)推理。\n"
        f"原始输入: {user_input}\n"
        f"初步意图: {intent_type}\n"
        f"实体: {json.dumps(entities, ensure_ascii=False)}\n\n"
        f"返回JSON格式: {{\"reasoned_description\": str, \"refined_confidence\": float, "
        f"\"needs_clarification\": bool, \"clarification_question\": str}}"
    )
    response = await llm.ainvoke([prompt, HumanMessage(content=f"深度推理用户指令: {user_input}")])

    try:
        return json.loads(response.content)
    except (json.JSONDecodeError, TypeError, AttributeError):
        return {"reasoned_description": intent_desc, "refined_confidence": 0.0, "needs_clarification": False, "clarification_question": ""}


_llm_instance: BaseChatModel | None = None


def _get_llm() -> BaseChatModel:
    global _llm_instance
    if _llm_instance is None:
        from langchain_openai import ChatOpenAI
        _llm_instance = ChatOpenAI(model="gpt-4o", temperature=0)
    return _llm_instance

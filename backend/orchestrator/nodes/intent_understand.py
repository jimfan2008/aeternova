from typing import Any

from orchestrator.master_state import MasterState, Intent, Entity


async def intent_understand(state: MasterState) -> MasterState:
    user_input = state.get("user_input", "")
    dialog_history = state.get("dialog_history", [])

    messages = []
    for msg in dialog_history:
        messages.append({"role": msg.get("role", "user"), "content": msg.get("content", "")})
    messages.append({"role": "user", "content": user_input})

    intent_data = await _llm_parse_intent(messages)

    state["intent"] = Intent(
        type=intent_data.get("intent_type", "unknown"),
        description=intent_data.get("description", ""),
        confidence=intent_data.get("confidence", 0.0),
    )
    state["entities"] = [Entity(**e) for e in intent_data.get("entities", [])]
    state["confidence"] = intent_data.get("confidence", 0.0)

    return state


async def _llm_parse_intent(messages: list[dict]) -> dict:
    from langchain_core.language_models.chat_models import BaseChatModel
    from langchain_core.messages import HumanMessage, SystemMessage

    llm = _get_llm()
    system_prompt = SystemMessage(
        content="你是一个意图识别助手。从用户的自然语言输入中提取意图类型、实体列表和置信度。"
        "返回JSON格式: {\"intent_type\": str, \"description\": str, \"confidence\": float, \"entities\": [{\"name\": str, \"type\": str, \"value\": str}]}"
    )
    human_input = messages[-1]["content"]
    response = await llm.ainvoke([system_prompt, HumanMessage(content=human_input)])
    import json

    try:
        return json.loads(response.content)
    except (json.JSONDecodeError, TypeError, AttributeError):
        return {"intent_type": "unknown", "description": "", "confidence": 0.0, "entities": []}


_llm_instance: BaseChatModel | None = None


def _get_llm() -> BaseChatModel:
    global _llm_instance
    if _llm_instance is None:
        from langchain_openai import ChatOpenAI
        _llm_instance = ChatOpenAI(model="gpt-4o", temperature=0)
    return _llm_instance

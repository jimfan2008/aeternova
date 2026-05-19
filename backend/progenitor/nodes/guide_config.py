import logging

from backend.progenitor.state import ProgenitorState
from backend.tools import notify_user

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3


async def guide_config(state: ProgenitorState) -> ProgenitorState:
    state["phase"] = "引导"

    await notify_user(content="欢迎进入Aeternova系统配置向导", type="text")

    company_name = None
    admin_email = None

    llm = _get_llm()
    if llm:
        from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
        import json

        try:
            system_prompt = SystemMessage(
                content="你是Aeternova始祖数字员工的配置引导助手。引导人类完成系统初始配置。"
                "你需要询问公司名称和管理员邮箱。用友好的方式提问。"
                "返回JSON: {\"greeting\": str, \"questions\": [{\"field\": str, \"prompt\": str, \"default\": str}]}"
            )
            response = await llm.ainvoke([system_prompt, HumanMessage(content="开始配置引导")])
            guide_data = json.loads(response.content)
            greeting = guide_data.get("greeting", "请完成以下配置")
            await notify_user(content=greeting, type="text")

            for q in guide_data.get("questions", []):
                field = q.get("field", "")
                prompt = q.get("prompt", "请输入")
                default = q.get("default", "")

                result = await notify_user(content=prompt, type="text")
                answer = result.get("content", default) or default

                if field == "company_name":
                    company_name = answer
                elif field == "admin_email":
                    admin_email = answer
        except Exception as e:
            logger.warning("LLM guided config failed, falling back to simple config: %s", e)

    if not company_name:
        attempts = 0
        while attempts < MAX_ATTEMPTS:
            try:
                company_result = await notify_user(content="请输入公司名称", type="text")
                if company_result.get("type") == "command" and company_result.get("content") == "/cancel":
                    raise TimeoutError("User cancelled configuration")
                if company_result.get("content"):
                    company_name = company_result["content"]
                    break
            except TimeoutError:
                attempts += 1
                if attempts >= MAX_ATTEMPTS:
                    raise

    if not admin_email:
        attempts = 0
        while attempts < MAX_ATTEMPTS:
            try:
                admin_result = await notify_user(content="请输入管理员邮箱", type="text")
                if admin_result.get("content"):
                    admin_email = admin_result["content"]
                    break
            except TimeoutError:
                attempts += 1
                if attempts >= MAX_ATTEMPTS:
                    raise

    state.setdefault("init_config", {})
    state["init_config"]["system"] = {
        "company_name": company_name,
        "admin_email": admin_email,
    }
    return state


def _get_llm():
    try:
        from backend.config import get_llm
        return get_llm()
    except Exception:
        return None

import logging

from backend.progenitor.state import ProgenitorState
from backend.tools import sys_bootstrap_agent

logger = logging.getLogger(__name__)


async def bootstrap_agent(state: ProgenitorState) -> ProgenitorState:
    state["phase"] = "创建Agent"

    template = "governance_admin"
    agent_capabilities = None
    agent_level = None
    agent_role = None

    llm = _get_llm()
    if llm:
        from langchain_core.messages import SystemMessage, HumanMessage
        import json

        try:
            system_prompt = SystemMessage(
                content="你是Aeternova始祖数字员工的Agent引导助手。确定首个AI数字员工的最佳配置。"
                "系统是集团管理系统，首个Agent应该是治理层管理员。"
                "返回JSON: {\"template\": str, \"name\": str, \"level\": str, \"role\": str, \"capabilities\": [str], \"reasoning\": str}"
            )
            init_config = state.get("init_config", {})
            human_input = HumanMessage(content=f"当前系统配置: {json.dumps(init_config, ensure_ascii=False, default=str)}")
            response = await llm.ainvoke([system_prompt, human_input])
            analysis = json.loads(response.content)
            template = analysis.get("template", template)
            agent_capabilities = analysis.get("capabilities")
            agent_level = analysis.get("level")
            agent_role = analysis.get("role")
        except Exception as e:
            logger.warning("LLM agent bootstrap planning failed: %s", e)

    result = await sys_bootstrap_agent(
        template=template,
        level=agent_level,
        role=agent_role,
        capabilities=agent_capabilities,
    )
    if result["status"] == "ok":
        agent = result["agent"]
        state.setdefault("created_agents", []).append(agent.get("编号", agent.get("id", "unknown")))
        try:
            from backend.agent_manager.skill_system import install_cold_start_skill
            install_cold_start_skill(agent_id=agent["id"], agent_name=agent.get("name", "agent"))
        except Exception:
            pass
    else:
        error_entry = {
            "node": "bootstrap_agent",
            "error": result.get("error", "Bootstrap failed"),
            "recoverable": result.get("recoverable", False),
        }
        state.setdefault("bootstrap_errors", []).append(error_entry)
    return state


def _get_llm():
    try:
        from backend.config import get_llm
        return get_llm()
    except Exception:
        return None

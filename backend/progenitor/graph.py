from langgraph.graph import StateGraph, END
from langchain_core.language_models.chat_models import BaseChatModel
from backend.progenitor.state import ProgenitorState, VALID_PHASES
from backend.progenitor.nodes.env_check import env_check
from backend.progenitor.nodes.dependency_install import dependency_install
from backend.progenitor.nodes.system_init import system_init
from backend.progenitor.nodes.knowledge_seed import knowledge_seed
from backend.progenitor.nodes.knowledge_verify import knowledge_verify
from backend.progenitor.nodes.bootstrap_agent import bootstrap_agent
from backend.progenitor.nodes.guide_config import guide_config
from backend.progenitor.nodes.health_check import health_check
from backend.progenitor.nodes.error_recovery import error_recovery


def _get_llm():
    try:
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model="gpt-4", temperature=0)
    except ImportError:
        from langchain_core.language_models.chat_models import BaseChatModel
        return BaseChatModel()


async def route_after_env_check(state: ProgenitorState) -> str:
    if state.get("bootstrap_errors"):
        return "error_recovery"
    return "dependency_install"


async def route_after_install(state: ProgenitorState) -> str:
    if state.get("bootstrap_errors"):
        return "error_recovery"
    return "system_init"


async def route_after_init(state: ProgenitorState) -> str:
    if state.get("bootstrap_errors"):
        return "error_recovery"
    return "knowledge_seed"


async def route_after_knowledge_seed(state: ProgenitorState) -> str:
    if state.get("bootstrap_errors"):
        return "error_recovery"
    return "knowledge_verify"


async def route_after_bootstrap(state: ProgenitorState) -> str:
    if state.get("bootstrap_errors"):
        return "error_recovery"
    return "guide_config"


async def route_after_verify(state: ProgenitorState) -> str:
    if state.get("bootstrap_errors"):
        return "error_recovery"
    return "guide_config"


async def route_after_guide(state: ProgenitorState) -> str:
    return "health_check"


async def route_after_recovery(state: ProgenitorState) -> str:
    if state.get("bootstrap_errors"):
        return "error_recovery"
    return "dependency_install"


workflow = StateGraph(ProgenitorState)

workflow.add_node("env_check", env_check)
workflow.add_node("dependency_install", dependency_install)
workflow.add_node("system_init", system_init)
workflow.add_node("knowledge_seed", knowledge_seed)
workflow.add_node("knowledge_verify", knowledge_verify)
workflow.add_node("bootstrap_agent", bootstrap_agent)
workflow.add_node("guide_config", guide_config)
workflow.add_node("health_check", health_check)
workflow.add_node("error_recovery", error_recovery)

workflow.add_conditional_edges(
    "env_check",
    route_after_env_check,
    {"dependency_install": "dependency_install", "error_recovery": "error_recovery"},
)

workflow.add_conditional_edges(
    "dependency_install",
    route_after_install,
    {"system_init": "system_init", "error_recovery": "error_recovery"},
)

workflow.add_conditional_edges(
    "system_init",
    route_after_init,
    {"knowledge_seed": "knowledge_seed", "error_recovery": "error_recovery"},
)

workflow.add_conditional_edges(
    "knowledge_seed",
    route_after_knowledge_seed,
    {"knowledge_verify": "knowledge_verify", "error_recovery": "error_recovery"},
)

workflow.add_conditional_edges(
    "knowledge_verify",
    route_after_verify,
    {"guide_config": "guide_config", "error_recovery": "error_recovery"},
)

workflow.add_conditional_edges(
    "bootstrap_agent",
    route_after_bootstrap,
    {"guide_config": "guide_config", "error_recovery": "error_recovery"},
)

workflow.add_conditional_edges(
    "guide_config",
    route_after_guide,
    {"health_check": "health_check"},
)

workflow.add_conditional_edges(
    "health_check",
    lambda s: END,
    {END: END},
)

workflow.add_conditional_edges(
    "error_recovery",
    route_after_recovery,
    {"dependency_install": "dependency_install", "error_recovery": "error_recovery"},
)

workflow.set_entry_point("env_check")

graph = workflow.compile()

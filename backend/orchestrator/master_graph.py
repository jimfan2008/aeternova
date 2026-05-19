from typing import Literal

from langgraph.graph import StateGraph, END

from orchestrator.master_state import MasterState
from orchestrator.nodes.intent_understand import intent_understand
from orchestrator.nodes.intent_reasoning import intent_reasoning
from orchestrator.nodes.context_enhance import context_enhance
from orchestrator.nodes.execution_planning import execution_planning
from orchestrator.nodes.agent_dispatch import agent_dispatch
from orchestrator.nodes.action_execute import action_execute
from orchestrator.nodes.result_fusion import result_fusion
from orchestrator.nodes.reflection import reflection
from orchestrator.nodes.distillation import distillation
from orchestrator.nodes.state_update import state_update
from orchestrator.nodes.result_feedback import result_feedback


def route_after_intent(state: MasterState) -> Literal["intent_reasoning", "context_enhance", "execution_planning"]:
    confidence = state.get("confidence", 0.0)
    intent_type = state.get("intent", {}).get("type", "")

    if confidence < 0.3:
        return "intent_reasoning"
    if intent_type in {"query", "search", "retrieve"}:
        return "context_enhance"
    return "execution_planning"


def route_after_planning(state: MasterState) -> Literal["agent_dispatch", "action_execute"]:
    plan = state.get("execution_plan", [])
    if not plan:
        return "action_execute"
    return "agent_dispatch"


def route_after_execution(state: MasterState) -> Literal["result_fusion", "action_execute"]:
    for action in state.get("execution_plan", []):
        if action.get("status") == "failed":
            return "result_fusion"
    for action in state.get("execution_plan", []):
        if action.get("status") != "completed":
            return "action_execute"
    return "result_fusion"


def build_master_graph() -> StateGraph:
    workflow = StateGraph(MasterState)

    workflow.add_node("intent_understand", intent_understand)
    workflow.add_node("intent_reasoning", intent_reasoning)
    workflow.add_node("context_enhance", context_enhance)
    workflow.add_node("execution_planning", execution_planning)
    workflow.add_node("agent_dispatch", agent_dispatch)
    workflow.add_node("action_execute", action_execute)
    workflow.add_node("result_fusion", result_fusion)
    workflow.add_node("reflection", reflection)
    workflow.add_node("distillation", distillation)
    workflow.add_node("state_update", state_update)
    workflow.add_node("result_feedback", result_feedback)

    workflow.set_entry_point("intent_understand")

    workflow.add_conditional_edges(
        "intent_understand",
        route_after_intent,
        {
            "intent_reasoning": "intent_reasoning",
            "context_enhance": "context_enhance",
            "execution_planning": "execution_planning",
        },
    )

    workflow.add_edge("intent_reasoning", "context_enhance")
    workflow.add_edge("context_enhance", "execution_planning")

    workflow.add_conditional_edges(
        "execution_planning",
        route_after_planning,
        {
            "agent_dispatch": "agent_dispatch",
            "action_execute": "action_execute",
        },
    )

    workflow.add_edge("agent_dispatch", "action_execute")

    workflow.add_conditional_edges(
        "action_execute",
        route_after_execution,
        {
            "result_fusion": "result_fusion",
            "action_execute": "action_execute",
        },
    )

    workflow.add_edge("result_fusion", "reflection")
    workflow.add_edge("reflection", "distillation")
    workflow.add_edge("distillation", "state_update")
    workflow.add_edge("state_update", "result_feedback")
    workflow.add_edge("result_feedback", END)

    return workflow.compile()

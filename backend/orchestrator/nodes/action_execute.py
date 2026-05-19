from orchestrator.master_state import MasterState, Action, Result


async def action_execute(state: MasterState) -> MasterState:
    execution_plan = state.get("execution_plan", [])
    action_results = state.get("action_results", [])

    for action in execution_plan:
        if action.get("status") == "completed":
            continue

        action["status"] = "in_progress"
        state["current_action"] = action

        result = await _execute_single_action(action, state)
        action_results.append(result)

        if result.get("success"):
            action["status"] = "completed"
        else:
            action["status"] = "failed"

        state["current_action"] = action

    state["execution_plan"] = execution_plan
    state["action_results"] = action_results

    return state


async def _execute_single_action(action: Action, state: MasterState) -> Result:
    subgraph = action.get("subgraph", "")
    tool = action.get("tool", "")
    params = action.get("params", {})
    step = action.get("step", 0)
    name = action.get("name", "")

    if tool:
        result = await _call_tool(tool, params, state)
        return Result(
            step=step,
            action=name,
            success=result.get("success", False),
            output=result.get("output", ""),
            data=result.get("data", {}),
        )

    if subgraph:
        result = await _call_subgraph(subgraph, params, state)
        return Result(
            step=step,
            action=name,
            success=result.get("success", False),
            output=result.get("output", ""),
            data=result.get("data", {}),
        )

    return Result(step=step, action=name, success=False, output="未指定subgraph或tool", data={})


async def _call_tool(tool_name: str, params: dict, state: MasterState) -> dict:
    from agent_runtime.tool_registry import ToolRegistry

    registry = ToolRegistry()
    try:
        func = registry.get_tool(tool_name)
        if func is None:
            return {"success": False, "output": f"Tool not found: {tool_name}", "data": {}}
        result = await func(**params)
        return {"success": True, "output": str(result), "data": result if isinstance(result, dict) else {}}
    except Exception as e:
        return {"success": False, "output": f"Tool execution failed: {e}", "data": {}}


async def _call_subgraph(subgraph_name: str, params: dict, state: MasterState) -> dict:
    from langgraph.graph import StateGraph

    try:
        graph = _get_subgraph(subgraph_name)
        if graph is None:
            return {"success": False, "output": f"SubGraph not found: {subgraph_name}", "data": {}}
        result = await graph.ainvoke(params)
        return {"success": True, "output": str(result), "data": result if isinstance(result, dict) else {}}
    except Exception as e:
        return {"success": False, "output": f"SubGraph execution failed: {e}", "data": {}}


_subgraph_registry: dict[str, StateGraph] = {}


def register_subgraph(name: str, graph: StateGraph):
    _subgraph_registry[name] = graph


def _get_subgraph(name: str) -> StateGraph | None:
    return _subgraph_registry.get(name)

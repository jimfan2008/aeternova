from orchestrator.master_state import MasterState


async def state_update(state: MasterState) -> MasterState:
    agent_id = state.get("agent_id", "")
    action_results = state.get("action_results", [])
    execution_plan = state.get("execution_plan", [])
    reflection = state.get("reflection", {})

    summary_parts = []
    success_count = 0
    fail_count = 0

    for result in action_results:
        if result.get("success"):
            success_count += 1
            summary_parts.append(f"步骤{result.get('step')}({result.get('action')})成功")
        else:
            fail_count += 1
            summary_parts.append(f"步骤{result.get('step')}({result.get('action')})失败: {result.get('output', '')}")

    progress = "completed" if fail_count == 0 else "partial" if success_count > 0 else "failed"

    update_payload = {
        "status": progress,
        "summary": "; ".join(summary_parts),
        "success_count": success_count,
        "fail_count": fail_count,
        "agent_id": agent_id,
        "reflection": {
            "success": reflection.get("success", False),
            "lessons": reflection.get("lessons", []),
        },
    }

    await _persist_state_update(state, update_payload)

    state["final_response"] = state.get("final_response", "") + (
        f"\n[状态更新] 执行完成: 成功{success_count}步, 失败{fail_count}步"
    )

    return state


async def _persist_state_update(state: MasterState, payload: dict):
    pass

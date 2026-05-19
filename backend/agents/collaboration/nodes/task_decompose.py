from typing import Any
import uuid


async def decompose_task(task_description: str, state: dict[str, Any]) -> dict[str, Any]:
    if not task_description or not task_description.strip():
        raise ValueError("任务描述不能为空")

    sub_tasks = [
        {"task_id": f"sub-{uuid.uuid4().hex[:8]}", "description": task_description, "dependencies": [], "required_capability": "general"},
    ]

    graph = {"nodes": sub_tasks, "edges": []}

    state["sub_tasks"] = sub_tasks
    state["collaboration_graph"] = graph
    return state


async def decompose_with_llm(task_description: str, state: dict[str, Any]) -> dict[str, Any]:
    return await decompose_task(task_description, state)


MAX_DEPTH = 5

def _validate_depth(task_description: str, depth: int = 0) -> None:
    if depth > MAX_DEPTH:
        raise ValueError("任务分解超过最大递归深度")

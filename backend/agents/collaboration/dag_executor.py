from typing import Any
from collections import deque


class DAGExecutor:
    def __init__(self, batch_size: int = 10):
        self.batch_size = batch_size

    def _topological_sort(self, sub_tasks: list[dict]) -> list[str]:
        task_map = {t["task_id"]: t for t in sub_tasks}
        in_degree: dict[str, int] = {}
        adj: dict[str, list[str]] = {}
        for t in sub_tasks:
            tid = t["task_id"]
            in_degree[tid] = len(t.get("dependencies", []))
            adj[tid] = []
        for t in sub_tasks:
            for dep in t.get("dependencies", []):
                if dep in adj:
                    adj[dep].append(t["task_id"])
        queue = deque([tid for tid, deg in in_degree.items() if deg == 0])
        result = []
        while queue:
            tid = queue.popleft()
            result.append(tid)
            for neighbor in adj.get(tid, []):
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)
        if len(result) != len(sub_tasks):
            raise ValueError("DAG中存在循环依赖")
        return result

    def _get_ready_tasks(self, sub_tasks: list[dict], completed: set[str], in_progress: set[str]) -> list[str]:
        ready = []
        for t in sub_tasks:
            tid = t["task_id"]
            if tid in completed or tid in in_progress:
                continue
            deps = set(t.get("dependencies", []))
            if deps.issubset(completed):
                ready.append(tid)
        return ready

    async def execute(self, sub_tasks: list[dict], task_assignments: dict[str, str],
                      executor_func: Any) -> dict:
        if not sub_tasks:
            return {"status": "completed", "results": {}, "failed": []}

        order = self._topological_sort(sub_tasks)
        task_map = {t["task_id"]: t for t in sub_tasks}
        completed: set[str] = set()
        failed: dict[str, str] = {}
        results: dict[str, Any] = {}
        in_progress: set[str] = set()

        while len(completed) + len(failed) < len(sub_tasks):
            ready = self._get_ready_tasks(sub_tasks, completed, in_progress)
            batch = ready[:self.batch_size]
            if not batch:
                if in_progress:
                    continue
                break
            for tid in batch:
                in_progress.add(tid)
            for tid in batch:
                try:
                    result = await executor_func(tid, task_map[tid], task_assignments.get(tid))
                    results[tid] = result
                    completed.add(tid)
                except Exception as e:
                    failed[tid] = str(e)
                finally:
                    in_progress.discard(tid)

        return {
            "status": "completed" if not failed else "partial_failure",
            "results": results,
            "failed": list(failed.keys()),
            "completed": list(completed),
        }

    async def execute_serial(self, sub_tasks: list[dict], task_assignments: dict[str, str],
                              executor_func: Any) -> dict:
        if not sub_tasks:
            return {"status": "completed", "results": {}, "failed": []}

        order = self._topological_sort(sub_tasks)
        task_map = {t["task_id"]: t for t in sub_tasks}
        results: dict[str, Any] = {}
        failed: dict[str, str] = {}

        for tid in order:
            deps = set(task_map[tid].get("dependencies", []))
            if not deps.issubset(set(results.keys())):
                failed[tid] = "dependency_failed"
                continue
            try:
                result = await executor_func(tid, task_map[tid], task_assignments.get(tid))
                results[tid] = result
            except Exception as e:
                failed[tid] = str(e)
                for t in sub_tasks:
                    if tid in t.get("dependencies", []):
                        failed[t["task_id"]] = "dependency_failed"

        return {
            "status": "completed" if not failed else "partial_failure",
            "results": results,
            "failed": list(failed.keys()),
            "completed": list(results.keys()),
        }

    async def execute_parallel(self, sub_tasks: list[dict], task_assignments: dict[str, str],
                                executor_func: Any) -> dict:
        return await self.execute(sub_tasks, task_assignments, executor_func)

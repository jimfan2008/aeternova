import json
import time
import logging
from typing import Any

logger = logging.getLogger(__name__)


class TaskPlanner:

    MAX_RETRIES = 3
    MAX_STEPS = 20

    async def decompose(self, goal: str, model=None) -> list[dict]:
        if model:
            return await self._llm_decompose(goal, model)
        return self._rule_decompose(goal)

    def _rule_decompose(self, goal: str) -> list[dict]:
        steps = []
        lines = [s.strip() for s in goal.replace("，", ",").replace("。", ".").split(",") if s.strip()]
        for i, line in enumerate(lines):
            steps.append({
                "step_id": i + 1,
                "description": line,
                "depends_on": list(range(1, i + 1)) if i > 0 else [],
                "status": "pending",
                "retries": 0,
                "result": None,
                "error": None,
            })
        if not steps:
            steps.append({
                "step_id": 1,
                "description": goal,
                "depends_on": [],
                "status": "pending",
                "retries": 0,
                "result": None,
                "error": None,
            })
        return steps

    async def _llm_decompose(self, goal: str, model) -> list[dict]:
        try:
            resp = await model.ainvoke([
                {"role": "system", "content": "将用户任务拆解为子任务列表，返回JSON数组：[{\"step_id\":1,\"description\":\"...\",\"depends_on\":[]}]"},
                {"role": "user", "content": goal},
            ])
            steps = json.loads(resp.content)
            for s in steps:
                s.setdefault("status", "pending")
                s.setdefault("retries", 0)
                s.setdefault("result", None)
                s.setdefault("error", None)
            return steps[:self.MAX_STEPS]
        except Exception:
            return self._rule_decompose(goal)

    async def execute(self, steps: list[dict], tool_invoke, model=None) -> list[dict]:
        executed: dict[int, Any] = {}
        for step in steps:
            step = await self._execute_step(step, tool_invoke, executed, model)
            executed[step["step_id"]] = step
        return steps

    async def _execute_step(self, step: dict, tool_invoke, executed: dict, model) -> dict:
        deps = step.get("depends_on", [])
        for dep_id in deps:
            dep = executed.get(dep_id)
            if dep and dep["status"] == "failed":
                step["status"] = "skipped"
                step["error"] = f"依赖任务 {dep_id} 失败，已跳过"
                return step

        alt_providers = [
            {"name": "calculator", "desc": "数学计算"},
            {"name": "web_search", "desc": "网络搜索"},
            {"name": "file_read", "desc": "文件读取"},
            {"name": "file_write", "desc": "文件写入"},
        ]

        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                tool_name = await self._match_tool(step["description"], alt_providers, model, attempt)
                if not tool_name:
                    step["status"] = "failed"
                    step["error"] = "无匹配工具"
                    return step

                kwargs = self._build_tool_kwargs(tool_name, step["description"])
                result = await tool_invoke(tool_name, **kwargs)
                if result.get("success"):
                    step["status"] = "completed"
                    step["result"] = result
                    return step

                if attempt < self.MAX_RETRIES:
                    step["error"] = f"第{attempt}次失败: {result.get('error','')}，正在重试..."
                    step["retries"] = attempt
                    await asyncio.sleep(1)

            except Exception as e:
                if attempt < self.MAX_RETRIES:
                    step["error"] = f"第{attempt}次异常: {e}，尝试降级方案..."
                    alt_providers = alt_providers[1:]
                else:
                    step["status"] = "failed"
                    step["error"] = f"已达最大重试次数({self.MAX_RETRIES}): {e}"
                    return step

        step["status"] = "failed"
        step["error"] = f"已达最大重试次数({self.MAX_RETRIES})"
        return step

    async def _match_tool(self, description: str, providers: list[dict], model, attempt: int) -> str | None:
        for p in providers:
            if any(kw in description.lower() for kw in self._keywords_for(p["name"])):
                return p["name"]
        if model and attempt == 1:
            try:
                resp = await model.ainvoke([
                    {"role": "system", "content": f"从以下工具中选择一个匹配用户需求的: {json.dumps(providers)}。只回复工具名。"},
                    {"role": "user", "content": description},
                ])
                name = resp.content.strip().strip('"').strip("'")
                if any(p["name"] == name for p in providers):
                    return name
            except Exception:
                pass
        return providers[0]["name"]

    def _keywords_for(self, tool_name: str) -> list[str]:
        kw_map = {
            "calculator": ["计算", "加", "减", "乘", "除", "等于", "多少", "结果", "总和"],
            "web_search": ["搜索", "查找", "查询", "搜索", "新闻", "天气", "GDP", "最新"],
            "file_read": ["读取", "打开", "查看文件", "读文件"],
            "file_write": ["写入", "保存", "创建文件", "写文件", "生成报表", "导出"],
        }
        return kw_map.get(tool_name, [])

    def _build_tool_kwargs(self, tool_name: str, description: str) -> dict:
        mapping = {
            "calculator": {"expression": self._extract_expression(description)},
            "web_search": {"query": description, "max_results": 5},
            "file_read": {"path": self._extract_path(description, "read")},
            "file_write": {"path": self._extract_path(description, "write"), "content": description},
        }
        return mapping.get(tool_name, {"query": description})

    def _extract_expression(self, text: str) -> str:
        import re
        nums = re.findall(r'[\d+\-*/().\s]+', text)
        if nums:
            longest = max(nums, key=len).strip()
            if longest:
                return longest[:50]
        return text[:50]

    def _extract_path(self, text: str, mode: str = "read") -> str:
        import re
        paths = re.findall(r'[/~][\w/\-.]+', text)
        if paths:
            return paths[0]
        return f"/tmp/aeternova_{mode}.txt"

    def format_result(self, steps: list[dict]) -> str:
        lines = []
        for s in steps:
            icon = {"completed": "✅", "failed": "❌", "skipped": "⏭️", "pending": "⏳"}.get(s["status"], "❓")
            desc = s.get("description", "")
            lines.append(f"{icon} 步骤{s['step_id']}: {desc} — {s['status']}")
            if s.get("error"):
                lines.append(f"   ⚠️ {s['error']}")
        return "\n".join(lines)


import asyncio

from __future__ import annotations
import asyncio
import json
import logging
import os
import time
import uuid
from enum import Enum
from typing import Any

from agent_runtime.tool_registry import ToolRegistry
from agent_runtime.task_planner import TaskPlanner
from agent_runtime.model_interface import ModelInterface
from agent_runtime.memory.memory_manager import MemoryManager
from agent_runtime import workspace

logger = logging.getLogger(__name__)


class AgentStatus(Enum):
    ENABLED = "启用"
    DISABLED = "停用"
    UNREGISTERED = "注销"


class AgentPod:
    def __init__(
        self,
        agent_id: str,
        tool_registry: ToolRegistry | None = None,
        memory: MemoryManager | None = None,
        model: ModelInterface | None = None,
        planner: TaskPlanner | None = None,
        name: str = "",
    ):
        self.agent_id = agent_id
        self.name = name or agent_id
        self.tool_registry = tool_registry or ToolRegistry.get_default()
        self.memory = memory or MemoryManager()
        self.model = model
        self.planner = planner or TaskPlanner()
        self.status = AgentStatus.ENABLED
        self._running_task: asyncio.Task | None = None
        self.workspace = workspace.init_workspace(agent_id)
        logger.info("AgentPod %s workspace: %s", agent_id, self.workspace)

    async def execute(self, user_input: str, session_id: str = "", context: dict | None = None) -> dict:
        if self.status != AgentStatus.ENABLED:
            return {"success": False, "error": f"Agent {self.agent_id} 状态不允许执行: {self.status.value}"}

        session_id = session_id or str(uuid.uuid4())
        context = context or {}
        start_time = time.time()

        ctx = {
            **context,
            "agent_id": self.agent_id,
            "workspace": self.workspace,
        }
        os.environ["AETEROVA_AGENT_ID"] = self.agent_id
        os.environ["AETEROVA_WORKSPACE"] = self.workspace

        try:
            state = await self.perceive(user_input, session_id, context)
            mem = await self.memory.retrieve_relevant(self.agent_id, user_input, session_id)
            state["memory"] = mem
            state = await self.reason(state)
            plan = await self.plan(state)
            state["plan"] = plan
            state = await self.act(state)
            state = await self.reflect(state)
            await self._store_memory(state, user_input, session_id, start_time)
            return {"success": True, "output": state.get("output", ""), "plan": plan, "execution_ms": int((time.time() - start_time) * 1000)}

        except Exception as e:
            logger.exception("Agent %s execution failed", self.agent_id)
            return {"success": False, "error": f"执行异常: {e}", "friendly": f"抱歉，处理过程中出现了问题：{e}。请重试或换个说法。"}

    async def perceive(self, user_input: str, session_id: str, context: dict) -> dict:
        input_type = self._detect_input_type(user_input)
        parsed = {"raw": user_input, "type": input_type, "session_id": session_id, "timestamp": time.time()}
        if input_type == "json":
            try:
                obj = json.loads(user_input)
                parsed["structured"] = obj
                parsed["intent"] = obj.get("intent") or obj.get("content", "")
            except Exception:
                parsed["type"] = "text"
        else:
            parsed["intent"] = user_input
        return parsed

    def _detect_input_type(self, text: str) -> str:
        text = text.strip()
        if text.startswith("{") or text.startswith("["):
            try:
                json.loads(text)
                return "json"
            except Exception:
                pass
        return "text"

    async def reason(self, state: dict) -> dict:
        intent = state.get("intent", "")
        mem = state.get("memory", {})
        if self.model:
            sys_prompt = f"你是Agent {self.name}（ID: {self.agent_id}），请分析用户意图。"
            ltm = mem.get("long_term", [])
            if ltm:
                ctx = "\n".join(m.get("content", "") for m in ltm[:3])
                sys_prompt += f"\n相关历史记忆：\n{ctx}"
            try:
                resp = await self.model.chat([
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": intent},
                ])
                state["reasoning"] = resp.get("content", "")
            except Exception as e:
                logger.warning("LLM reasoning failed: %s", e)
                state["reasoning"] = f"用户意图：{intent}"
        else:
            state["reasoning"] = f"用户意图：{intent}"
        return state

    async def plan(self, state: dict) -> list[dict]:
        intent = state.get("intent", "")
        steps = await self.planner.decompose(intent, self.model)
        return steps

    async def act(self, state: dict) -> dict:
        plan = state.get("plan", [])
        if not plan:
            state["output"] = state.get("reasoning", "")
            return state

        steps = await self.planner.execute(plan, self._invoke_tool, self.model)
        output_parts = []
        for s in steps:
            if s["status"] == "completed" and s.get("result"):
                r = s["result"]
                val = r.get("result") or r.get("content") or json.dumps(r, ensure_ascii=False)
                output_parts.append(str(val))
            elif s["status"] == "failed":
                output_parts.append(f"（{s.get('description','')} 执行失败: {s.get('error','')}）")

        if output_parts:
            state["output"] = "\n".join(output_parts)
        else:
            state["output"] = state.get("reasoning", "")
        state["plan_result"] = self.planner.format_result(steps)
        return state

    async def _invoke_tool(self, name: str, **kwargs) -> dict:
        try:
            tool = self.tool_registry.get_tool(name)
            if tool is None:
                return {"success": False, "error": f"工具 {name} 未注册或已禁用"}
            return await tool.execute(**kwargs)
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def reflect(self, state: dict) -> dict:
        if self.model and state.get("output"):
            try:
                resp = await self.model.chat([
                    {"role": "system", "content": "评估执行结果是否完整，返回JSON: {\"complete\": bool, \"issues\": []}"},
                    {"role": "user", "content": f"任务：{state.get('intent','')}\n结果：{state.get('output','')}"},
                ])
                import json as _json
                try:
                    state["reflection"] = _json.loads(resp.get("content", "{}"))
                except Exception:
                    state["reflection"] = {"complete": True, "issues": []}
            except Exception as e:
                state["reflection"] = {"complete": True, "issues": [str(e)]}
        else:
            state["reflection"] = {"complete": True, "issues": []}
        return state

    async def _store_memory(self, state: dict, user_input: str, session_id: str, start_time: float):
        try:
            await self.memory.store_short_term(self.agent_id, session_id, {"role": "user", "content": user_input})
            output = state.get("output", "")
            if output:
                await self.memory.store_short_term(self.agent_id, session_id, {"role": "agent", "content": output})
            if len(output) > 50:
                await self.memory.store_long_term(self.agent_id, output[:500], tags=["auto"], importance=0.3)
            await self.memory.store_episode(self.agent_id, {
                "task_type": "dialog",
                "task_id": session_id,
                "input": {"content": user_input},
                "output": {"content": output},
                "success": True,
                "duration_ms": int((time.time() - start_time) * 1000),
            })
        except Exception as e:
            logger.warning("Memory store failed: %s", e)

    async def health_check(self) -> dict:
        issues = []
        if self.model:
            h = await self.model.health_check()
            if not h.get("healthy"):
                issues.append(f"模型不可用: {h.get('error','')}")
        return {"healthy": len(issues) == 0, "status": self.status.value, "issues": issues}

    async def enable(self):
        self.status = AgentStatus.ENABLED
        logger.info("Agent %s 已启用", self.agent_id)

    async def disable(self):
        self.status = AgentStatus.DISABLED
        logger.info("Agent %s 已停用", self.agent_id)

    async def unregister(self):
        old_id = self.agent_id
        self.status = AgentStatus.UNREGISTERED
        await self.memory.clear_agent(self.agent_id)
        workspace.clean_workspace(self.agent_id)
        logger.info("Agent %s 已注销，记忆和工作空间已清理", old_id)


class PodRegistry:
    def __init__(self):
        self._pods: dict[str, AgentPod] = {}

    def register(self, pod: AgentPod):
        self._pods[pod.agent_id] = pod

    def unregister(self, agent_id: str):
        pod = self._pods.pop(agent_id, None)
        if pod:
            asyncio.create_task(pod.unregister())

    def get(self, agent_id: str) -> AgentPod | None:
        return self._pods.get(agent_id)

    def list(self, include_disabled: bool = False) -> list[AgentPod]:
        pods = list(self._pods.values())
        if not include_disabled:
            pods = [p for p in pods if p.status == AgentStatus.ENABLED]
        return pods

    def list_by_capability(self, capability: str) -> list[AgentPod]:
        return [p for p in self._pods.values() if p.status == AgentStatus.ENABLED]

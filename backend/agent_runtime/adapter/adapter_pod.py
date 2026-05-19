import asyncio
import logging

from agent_runtime.adapter.base import AgentAdapter
from agent_runtime.adapter.registry import AdapterRegistry
from agent_runtime.pod import AgentStatus

logger = logging.getLogger(__name__)


class AdapterPod:
    """Lightweight pod that wraps a third-party AgentAdapter.

    Provides the same run_async/enable/disable/unregister interface as
    AgentPod, so it can be managed by PodRegistry alongside native pods.
    """

    def __init__(self, adapter: AgentAdapter):
        self.adapter = adapter
        self.agent_id = adapter.agent_id
        self.status = AgentStatus.ENABLED
        self._running_task: asyncio.Task | None = None

    async def execute_cycle(self, initial_state: dict) -> dict:
        if self.status == AgentStatus.UNREGISTERED:
            raise RuntimeError(f"AdapterPod {self.agent_id} 已注销")
        if self.status == AgentStatus.DISABLED:
            raise RuntimeError(f"AdapterPod {self.agent_id} 已停用")
        prompt = initial_state.get("user_input", initial_state.get("prompt", ""))
        result = await self.adapter.execute(prompt=prompt, context=initial_state)
        return {
            "adapter_id": self.agent_id,
            "adapter_type": self.adapter.agent_type,
            "output": result.output,
            "tool_calls": result.tool_calls,
            "error": result.error,
            "metadata": result.metadata,
        }

    async def run_async(self, initial_state: dict) -> dict:
        if self._running_task and not self._running_task.done():
            raise RuntimeError(f"AdapterPod {self.agent_id} 正在执行中")
        self._running_task = asyncio.create_task(self.execute_cycle(initial_state))
        return await self._running_task

    async def enable(self):
        self.status = AgentStatus.ENABLED
        await self.adapter.initialize()
        logger.info("AdapterPod %s 已启用", self.agent_id)

    async def disable(self):
        self.status = AgentStatus.DISABLED
        if self._running_task and not self._running_task.done():
            await self._running_task
        logger.info("AdapterPod %s 已停用", self.agent_id)

    async def unregister(self):
        old_id = self.agent_id
        self.status = AgentStatus.UNREGISTERED
        if self._running_task and not self._running_task.done():
            await self._running_task
        await self.adapter.shutdown()
        logger.info("AdapterPod %s 已注销", old_id)


async def register_adapter_pod(adapter: AgentAdapter, pod_registry, adapter_registry: AdapterRegistry | None = None) -> str:
    """Convenience: initialize adapter, wrap in pod, register in pod_registry."""
    await adapter.initialize()
    pod = AdapterPod(adapter)
    pod_registry.register(pod)
    if adapter_registry:
        adapter_registry.register(adapter)
    return adapter.agent_id

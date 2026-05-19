import pytest
from agent_runtime.adapter.adapter_pod import AdapterPod, register_adapter_pod
from agent_runtime.adapter.base import AgentAdapter, AgentResult, Capability, HealthStatus
from agent_runtime.pod import PodRegistry, AgentStatus


class SimpleAdapter(AgentAdapter):
    def __init__(self, agent_id="adapter-001"):
        super().__init__(agent_id)
        self.agent_type = "test"
        self.capabilities = [Capability(name="echo")]
        self.initialized = False
        self.shutdown_called = False

    async def _execute_impl(self, prompt, context):
        return AgentResult(output=f"echo: {prompt}")

    async def initialize(self):
        self.initialized = True

    async def shutdown(self):
        self.shutdown_called = True

    async def health_check(self):
        return HealthStatus(healthy=True)


class TestAdapterPod:
    @pytest.mark.asyncio
    async def test_execute_cycle(self):
        pod = AdapterPod(SimpleAdapter())
        result = await pod.execute_cycle({"user_input": "hello"})
        assert result["output"] == "echo: hello"
        assert result["adapter_id"] == "adapter-001"
        assert result["adapter_type"] == "test"

    @pytest.mark.asyncio
    async def test_run_async(self):
        pod = AdapterPod(SimpleAdapter())
        result = await pod.run_async({"user_input": "hi"})
        assert result["output"] == "echo: hi"

    @pytest.mark.asyncio
    async def test_enable(self):
        pod = AdapterPod(SimpleAdapter())
        await pod.enable()
        assert pod.status == AgentStatus.ENABLED
        assert pod.adapter.initialized

    @pytest.mark.asyncio
    async def test_disable(self):
        pod = AdapterPod(SimpleAdapter())
        await pod.disable()
        assert pod.status == AgentStatus.DISABLED

    @pytest.mark.asyncio
    async def test_unregister(self):
        pod = AdapterPod(SimpleAdapter())
        await pod.unregister()
        assert pod.status == AgentStatus.UNREGISTERED
        assert pod.adapter.shutdown_called

    @pytest.mark.asyncio
    async def test_disabled_rejects_execution(self):
        pod = AdapterPod(SimpleAdapter())
        await pod.disable()
        with pytest.raises(RuntimeError):
            await pod.execute_cycle({"user_input": "x"})

    @pytest.mark.asyncio
    async def test_register_in_pod_registry(self):
        pod_registry = PodRegistry()
        adapter = SimpleAdapter()
        agent_id = await register_adapter_pod(adapter, pod_registry)
        assert agent_id == "adapter-001"
        assert pod_registry.get("adapter-001") is not None

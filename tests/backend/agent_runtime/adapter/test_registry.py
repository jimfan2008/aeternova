import pytest
from agent_runtime.adapter.registry import AdapterRegistry
from agent_runtime.adapter.base import AgentAdapter, AgentResult, Capability, HealthStatus


class FixedAdapter(AgentAdapter):
    def __init__(self, agent_id, agent_type="test", caps=None):
        super().__init__(agent_id)
        self.agent_type = agent_type
        self.capabilities = caps or [Capability(name="base")]

    async def _execute_impl(self, prompt, context):
        return AgentResult(output=prompt)

    async def health_check(self):
        return HealthStatus(healthy=True)


class TestAdapterRegistry:
    @pytest.mark.asyncio
    async def test_register_and_get(self):
        reg = AdapterRegistry()
        a = FixedAdapter("a1")
        reg.register(a)
        assert reg.get("a1") is a

    @pytest.mark.asyncio
    async def test_unregister(self):
        reg = AdapterRegistry()
        a = FixedAdapter("a1")
        reg.register(a)
        reg.unregister("a1")
        assert reg.get("a1") is None

    @pytest.mark.asyncio
    async def test_list_all(self):
        reg = AdapterRegistry()
        reg.register(FixedAdapter("a1"))
        reg.register(FixedAdapter("a2"))
        assert len(reg.list_all()) == 2

    @pytest.mark.asyncio
    async def test_list_enabled_excludes_disabled(self):
        reg = AdapterRegistry()
        a1 = FixedAdapter("a1")
        a2 = FixedAdapter("a2")
        a2.status = "停用"
        reg.register(a1)
        reg.register(a2)
        assert len(reg.list_enabled()) == 1

    @pytest.mark.asyncio
    async def test_list_by_capability(self):
        reg = AdapterRegistry()
        a1 = FixedAdapter("a1", caps=[Capability(name="search")])
        a2 = FixedAdapter("a2", caps=[Capability(name="code")])
        reg.register(a1)
        reg.register(a2)
        result = reg.list_by_capability("search")
        assert len(result) == 1
        assert result[0].agent_id == "a1"

    @pytest.mark.asyncio
    async def test_list_by_type(self):
        reg = AdapterRegistry()
        reg.register(FixedAdapter("a1", agent_type="mcp"))
        reg.register(FixedAdapter("a2", agent_type="http"))
        result = reg.list_by_type("mcp")
        assert len(result) == 1
        assert result[0].agent_id == "a1"

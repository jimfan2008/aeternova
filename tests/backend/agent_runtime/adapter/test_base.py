import pytest
from agent_runtime.adapter.base import AgentAdapter, AgentResult, Capability, HealthStatus


class MockAdapter(AgentAdapter):
    def __init__(self, agent_id="mock-001", name="MockAgent"):
        super().__init__(agent_id, name)
        self.agent_type = "mock"
        self.capabilities = [Capability(name="mock_cap", description="mock")]
        self.executed_prompts = []

    async def _execute_impl(self, prompt, context):
        self.executed_prompts.append(prompt)
        return AgentResult(output=f"mock: {prompt}", tool_calls=[])

    async def health_check(self):
        return HealthStatus(healthy=True)

    async def get_capabilities(self):
        return self.capabilities


class TestAgentAdapter:
    @pytest.mark.asyncio
    async def test_execute_returns_result(self):
        adapter = MockAdapter()
        result = await adapter.execute("hello")
        assert result.output == "mock: hello"

    @pytest.mark.asyncio
    async def test_execute_accepts_context(self):
        adapter = MockAdapter()
        result = await adapter.execute("hello", {"user": "alice"})
        assert result.output == "mock: hello"

    @pytest.mark.asyncio
    async def test_get_capabilities(self):
        adapter = MockAdapter()
        caps = await adapter.get_capabilities()
        assert len(caps) == 1
        assert caps[0].name == "mock_cap"

    @pytest.mark.asyncio
    async def test_health_check_default(self):
        adapter = MockAdapter()
        status = await adapter.health_check()
        assert status.healthy is True

    @pytest.mark.asyncio
    async def test_initialize_and_shutdown(self):
        adapter = MockAdapter()
        await adapter.initialize()
        await adapter.shutdown()

    @pytest.mark.asyncio
    async def test_agent_id_and_type(self):
        adapter = MockAdapter("agent-x", "XAgent")
        assert adapter.agent_id == "agent-x"
        assert adapter.name == "XAgent"
        assert adapter.agent_type == "mock"

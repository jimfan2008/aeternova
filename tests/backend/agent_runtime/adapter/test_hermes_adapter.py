import pytest
from agent_runtime.adapter.hermes_adapter import HermesAdapter, HermesHTTPAdapter


class TestHermesAdapter:
    @pytest.mark.asyncio
    async def test_initial_defaults(self):
        adapter = HermesAdapter("hermes-test")
        assert adapter.agent_type == "hermes"
        assert adapter.agent_id == "hermes-test"

    @pytest.mark.asyncio
    async def test_default_capabilities(self):
        adapter = HermesAdapter("hermes-test")
        caps = await adapter.get_capabilities()
        names = [c.name for c in caps]
        assert "深度推理" in names
        assert "代码执行" in names
        assert "搜索" in names
        assert "记忆" in names


class TestHermesHTTPAdapter:
    @pytest.mark.asyncio
    async def test_initial_defaults(self):
        adapter = HermesHTTPAdapter("hermes-http-test")
        assert adapter.agent_type == "hermes-http"
        assert adapter.agent_id == "hermes-http-test"

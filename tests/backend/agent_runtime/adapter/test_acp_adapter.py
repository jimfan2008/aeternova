import pytest
from agent_runtime.adapter.acp_adapter import ACPAdapter, ACPClient


class TestACPClient:
    @pytest.mark.asyncio
    async def test_execute_without_connect_raises(self):
        client = ACPClient(["echo"])
        with pytest.raises(RuntimeError, match="not connected"):
            await client._rpc_call("test", {})


class TestACPAdapter:
    @pytest.mark.asyncio
    async def test_initial_defaults(self):
        adapter = ACPAdapter("acp-test", ["echo"])
        assert adapter.agent_type == "acp"
        assert adapter.agent_id == "acp-test"

    @pytest.mark.asyncio
    async def test_health_no_process(self):
        adapter = ACPAdapter("acp-test", ["echo"])
        status = await adapter.health_check()
        assert status.healthy is False

    @pytest.mark.asyncio
    async def test_shutdown_cleans_up(self):
        adapter = ACPAdapter("acp-test", ["echo"])
        await adapter.shutdown()

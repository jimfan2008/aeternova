import pytest
from agent_runtime.adapter.mcp_adapter import MCPAdapter
from unittest.mock import AsyncMock, patch


class TestMCPAdapter:
    @pytest.mark.asyncio
    async def test_initial_type_and_id(self):
        adapter = MCPAdapter("mcp-test", "http://localhost:8080")
        assert adapter.agent_type == "mcp"
        assert adapter.server_url == "http://localhost:8080"

    @pytest.mark.asyncio
    async def test_execute_without_init_returns_error(self):
        adapter = MCPAdapter("mcp-test", "http://localhost:8080")
        result = await adapter.execute("hello")
        assert result.error == "MCP client not initialized"

    @pytest.mark.asyncio
    async def test_health_without_init(self):
        adapter = MCPAdapter("mcp-test", "http://localhost:8080")
        status = await adapter.health_check()
        assert status.healthy is False

    @pytest.mark.asyncio
    async def test_shutdown_clears_client(self):
        adapter = MCPAdapter("mcp-test", "http://localhost:8080")
        await adapter.shutdown()
        assert adapter._client is None

import pytest
from agent_runtime.adapter.http_adapter import HTTPAdapter
from unittest.mock import AsyncMock, patch


class TestHTTPAdapter:
    @pytest.mark.asyncio
    async def test_execute_calls_http_endpoint(self):
        import httpx
        adapter = HTTPAdapter("http-test", "http://localhost:8000")
        mock_response = httpx.Response(200, json={
            "choices": [{"message": {"content": "response text", "tool_calls": []}}],
            "model": "test-model",
            "usage": {},
        })
        adapter._client = httpx.AsyncClient(transport=httpx.MockTransport(lambda req: mock_response))
        result = await adapter.execute("hello")
        assert result.output == "response text"

    @pytest.mark.asyncio
    async def test_health_check(self):
        adapter = HTTPAdapter("http-test", "http://localhost:8000")
        mock_response = AsyncMock()
        mock_response.is_success = True

        async def mock_get(*args, **kwargs):
            return mock_response

        adapter._client.get = mock_get
        status = await adapter.health_check()
        assert status.healthy is True

    @pytest.mark.asyncio
    async def test_initial_defaults(self):
        adapter = HTTPAdapter("http-test", "http://localhost:8000")
        assert adapter.agent_type == "http"
        assert adapter.base_url == "http://localhost:8000"

    @pytest.mark.asyncio
    async def test_execute_network_error(self):
        adapter = HTTPAdapter("http-test", "http://localhost:8000")

        async def mock_post(*args, **kwargs):
            raise ConnectionError("connection refused")

        adapter._client.post = mock_post
        result = await adapter.execute("hello")
        assert result.error is not None

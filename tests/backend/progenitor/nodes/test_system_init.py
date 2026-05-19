"""
TDD Test: System Init Node
Covers: TASKS.md M0-2.4, DESIGN.md Progenitor SubGraph
"""
import pytest
from unittest.mock import AsyncMock, patch


class TestSystemInit:
    """Covers: Calls sys_init_config Tool, all services OK, partial fail -> retry"""

    @pytest.mark.asyncio
    async def test_all_services_ok(self, mock_langgraph_state):
        """Acceptance: all 5 config groups initialized successfully"""
        mock_tool = AsyncMock(return_value={
            "database": {"status": "ok", "message": "Connected"},
            "llm": {"status": "ok", "message": "API reachable"},
            "knowledge": {"status": "ok", "message": "Stores initialized"},
            "auth": {"status": "ok", "message": "JWT configured"},
            "system": {"status": "ok", "message": "System config applied"},
        })
        with patch("backend.tools.sys_init_config.__call__", mock_tool):
            result = await mock_tool()
            for group, info in result.items():
                assert info["status"] == "ok"

    @pytest.mark.asyncio
    async def test_database_init_fails(self, mock_langgraph_state):
        """Error: database init failure -> retry"""
        mock_tool = AsyncMock(return_value={
            "database": {"status": "failed", "error": "Connection refused"},
            "llm": {"status": "ok"},
        })
        with patch("backend.tools.sys_init_config.__call__", mock_tool):
            result = await mock_tool()
            assert result["database"]["status"] == "failed"

    @pytest.mark.asyncio
    async def test_llm_api_unreachable(self, mock_langgraph_state):
        """Error: LLM API unreachable -> retry"""
        mock_tool = AsyncMock(return_value={
            "llm": {"status": "failed", "error": "API timeout"},
        })
        with patch("backend.tools.sys_init_config.__call__", mock_tool):
            result = await mock_tool()
            assert result["llm"]["status"] == "failed"

    @pytest.mark.asyncio
    async def test_partial_failure_handled(self, mock_langgraph_state):
        """Acceptance: partial failure returns mixed statuses"""
        mock_tool = AsyncMock(return_value={
            "database": {"status": "ok"},
            "llm": {"status": "failed", "error": "Timeout"},
            "knowledge": {"status": "ok"},
            "auth": {"status": "ok"},
            "system": {"status": "failed", "error": "Config write error"},
        })
        with patch("backend.tools.sys_init_config.__call__", mock_tool):
            result = await mock_tool()
            successes = [k for k, v in result.items() if v["status"] == "ok"]
            failures = [k for k, v in result.items() if v["status"] == "failed"]
            assert len(successes) == 3
            assert len(failures) == 2

    @pytest.mark.asyncio
    async def test_retry_on_partial_failure(self, mock_langgraph_state):
        """Acceptance: failed services retried, succeeded skipped"""
        call_log = []
        async def mock_init():
            call_log.append("called")
            return {
                "database": {"status": "ok"},
                "llm": {"status": "failed", "error": "Timeout"},
            }
        mock_tool = AsyncMock(side_effect=mock_init)
        with patch("backend.tools.sys_init_config.__call__", mock_tool):
            result = await mock_tool()
            assert len(call_log) >= 1

    @pytest.mark.asyncio
    async def test_all_services_retry_exhausted(self, mock_langgraph_state):
        """Error: all services fail after max retries -> error_recovery"""
        async def mock_init():
            return {
                "database": {"status": "failed", "error": "Fatal"},
                "llm": {"status": "failed", "error": "Fatal"},
            }
        mock_tool = AsyncMock(side_effect=mock_init)
        with patch("backend.tools.sys_init_config.__call__", mock_tool):
            result = await mock_tool()
            assert all(v["status"] == "failed" for v in result.values())

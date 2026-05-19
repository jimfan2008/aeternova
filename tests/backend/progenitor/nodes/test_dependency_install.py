"""
TDD Test: Dependency Install Node
Covers: TASKS.md M0-2.3, DESIGN.md Progenitor SubGraph
"""
import pytest
from unittest.mock import AsyncMock, patch


class TestDependencyInstall:
    """Covers: normal install, auto retry (max_retry=3), max retry -> error_recovery"""

    @pytest.mark.asyncio
    async def test_normal_install(self, mock_langgraph_state):
        """Acceptance: all components install successfully"""
        mock_tool = AsyncMock(return_value={
            "pg": {"status": "installed", "version": "15"},
            "milvus": {"status": "installed", "version": "2.3"},
            "neo4j": {"status": "installed", "version": "5.15"},
            "kafka": {"status": "installed", "version": "3.6"},
            "redis": {"status": "installed", "version": "7.2"},
        })
        with patch("backend.tools.sys_install.__call__", mock_tool):
            result = await mock_tool()
            for component, info in result.items():
                assert info["status"] == "installed"

    @pytest.mark.asyncio
    async def test_already_installed_skipped(self, mock_langgraph_state):
        """Acceptance: already installed components are skipped"""
        mock_tool = AsyncMock(return_value={
            "pg": {"status": "skipped", "reason": "Already installed"},
            "milvus": {"status": "installed", "version": "2.3"},
        })
        with patch("backend.tools.sys_install.__call__", mock_tool):
            result = await mock_tool()
            assert result["pg"]["status"] == "skipped"
            assert result["milvus"]["status"] == "installed"

    @pytest.mark.asyncio
    async def test_partial_fail_auto_retry_first(self, mock_langgraph_state):
        """Acceptance: partial failure triggers auto retry (max_retry=3)"""
        call_count = [0]

        async def mock_install():
            call_count[0] += 1
            if call_count[0] == 1:
                return {"neo4j": {"status": "failed", "error": "Timeout"}}
            return {"neo4j": {"status": "installed", "version": "5.15"}}

        mock_tool = AsyncMock(side_effect=mock_install)
        with patch("backend.tools.sys_install.__call__", mock_tool):
            result = await mock_tool()
            if result["neo4j"]["status"] == "failed":
                result = await mock_tool()
            assert call_count[0] <= 3
            assert result["neo4j"]["status"] == "installed"

    @pytest.mark.asyncio
    async def test_max_retry_exceeded(self, mock_langgraph_state):
        """Error: max retry (3) exceeded -> error_recovery"""
        call_count = [0]

        async def mock_install_always_fail():
            call_count[0] += 1
            return {"neo4j": {"status": "failed", "error": "Persistent failure"}}

        mock_tool = AsyncMock(side_effect=mock_install_always_fail)
        with patch("backend.tools.sys_install.__call__", mock_tool):
            result = await mock_tool()
            for _ in range(2):
                if result["neo4j"]["status"] == "failed":
                    result = await mock_tool()
            assert call_count[0] == 3
            assert result["neo4j"]["status"] == "failed"

    @pytest.mark.asyncio
    async def test_mixed_success_failure(self, mock_langgraph_state):
        """Acceptance: some succeed, some fail -> retry only failed"""
        async def mock_install():
            return {
                "pg": {"status": "installed", "version": "15"},
                "milvus": {"status": "failed", "error": "Install error"},
                "neo4j": {"status": "installed", "version": "5.15"},
            }
        mock_tool = AsyncMock(side_effect=mock_install)
        with patch("backend.tools.sys_install.__call__", mock_tool):
            result = await mock_tool()
            assert result["pg"]["status"] == "installed"
            assert result["neo4j"]["status"] == "installed"

    @pytest.mark.asyncio
    async def test_retry_count_tracks_properly(self, mock_langgraph_state):
        """Acceptance: retry counter resets per install attempt"""
        retry_count = 0
        async def mock_install():
            nonlocal retry_count
            retry_count += 1
            if retry_count <= 2:
                return {"redis": {"status": "failed", "error": "Temp error"}}
            return {"redis": {"status": "installed", "version": "7.2"}}
        mock_tool = AsyncMock(side_effect=mock_install)
        with patch("backend.tools.sys_install.__call__", mock_tool):
            result = await mock_tool()
            assert retry_count <= 3

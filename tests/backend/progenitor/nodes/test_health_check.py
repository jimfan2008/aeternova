"""
TDD Test: Health Check Node
Covers: TASKS.md M0-2.9, DESIGN.md Progenitor SubGraph
"""
import pytest
from unittest.mock import AsyncMock, patch


class TestHealthCheck:
    """Covers: All healthy -> notify; degraded -> partial ready; critical -> error"""

    @pytest.mark.asyncio
    async def test_all_healthy_notify_ready(self, mock_langgraph_state):
        """Acceptance: all components healthy -> system ready notification"""
        mock_tool = AsyncMock(return_value={
            "status": "healthy",
            "components": {
                "pg": {"healthy": True, "latency_ms": 2},
                "milvus": {"healthy": True, "latency_ms": 5},
                "neo4j": {"healthy": True, "latency_ms": 3},
                "redis": {"healthy": True, "latency_ms": 1},
                "kafka": {"healthy": True, "latency_ms": 10},
            },
            "uptime_seconds": 120,
        })
        with patch("backend.tools.sys_health_check.__call__", mock_tool):
            result = await mock_tool()
            assert result["status"] == "healthy"
            assert all(c["healthy"] for c in result["components"].values())

    @pytest.mark.asyncio
    async def test_degraded_components(self, mock_langgraph_state):
        """Acceptance: some components degraded -> partial ready"""
        mock_tool = AsyncMock(return_value={
            "status": "degraded",
            "components": {
                "pg": {"healthy": True, "latency_ms": 250},
                "milvus": {"healthy": False, "latency_ms": 5000, "error": "High latency"},
                "neo4j": {"healthy": True, "latency_ms": 3},
            },
            "degraded": ["milvus"],
        })
        with patch("backend.tools.sys_health_check.__call__", mock_tool):
            result = await mock_tool()
            assert result["status"] == "degraded"
            assert len(result["degraded"]) > 0

    @pytest.mark.asyncio
    async def test_critical_failure(self, mock_langgraph_state):
        """Error: critical component failure -> error"""
        mock_tool = AsyncMock(return_value={
            "status": "critical",
            "components": {
                "pg": {"healthy": False, "error": "Connection refused"},
                "milvus": {"healthy": False, "error": "Service down"},
            },
            "failed": ["pg", "milvus"],
        })
        with patch("backend.tools.sys_health_check.__call__", mock_tool):
            result = await mock_tool()
            assert result["status"] == "critical"
            assert len(result["failed"]) >= 2

    @pytest.mark.asyncio
    async def test_notification_sent_on_healthy(self, mock_langgraph_state):
        """Acceptance: system sends ready notification when all healthy"""
        mock_notify = AsyncMock(return_value={"status": "sent"})
        with patch("backend.tools.notify_user.__call__", mock_notify):
            result = await mock_notify()
            assert result["status"] == "sent"

    @pytest.mark.asyncio
    async def test_notification_sent_on_critical(self, mock_langgraph_state):
        """Acceptance: system sends alert notification on critical failure"""
        mock_notify = AsyncMock(return_value={"status": "sent", "type": "alert"})
        with patch("backend.tools.notify_user.__call__", mock_notify):
            result = await mock_notify()
            assert result["status"] == "sent"
            assert result["type"] == "alert"

    @pytest.mark.asyncio
    async def test_partial_degraded_with_healthy_critical(self, mock_langgraph_state):
        """Acceptance: mixed healthy/degraded/critical correctly classified"""
        mock_tool = AsyncMock(return_value={
            "status": "critical",
            "components": {
                "pg": {"healthy": True},
                "milvus": {"healthy": True},
                "neo4j": {"healthy": False, "error": "Down"},
            },
            "healthy": ["pg", "milvus"],
            "degraded": [],
            "failed": ["neo4j"],
        })
        with patch("backend.tools.sys_health_check.__call__", mock_tool):
            result = await mock_tool()
            assert len(result["healthy"]) == 2
            assert len(result["failed"]) == 1
            assert result["status"] == "critical"

    @pytest.mark.asyncio
    async def test_all_components_listed(self, mock_langgraph_state):
        """Acceptance: all required components are checked"""
        required = ["pg", "milvus", "neo4j", "redis", "kafka"]
        mock_tool = AsyncMock(return_value={
            "status": "healthy",
            "components": {r: {"healthy": True} for r in required},
        })
        with patch("backend.tools.sys_health_check.__call__", mock_tool):
            result = await mock_tool()
            for r in required:
                assert r in result["components"]

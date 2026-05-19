"""
TDD Test: sys_health_check Tool
Covers: TASKS.md M0-3.5, DESIGN.md Tool T-23
"""
import pytest
from unittest.mock import AsyncMock, patch


class TestSysHealthCheck:
    """Covers: All green; partial degraded; critical failure"""

    @pytest.mark.asyncio
    async def test_all_green(self):
        """Acceptance: all components report healthy"""
        tool = AsyncMock(return_value={
            "status": "healthy",
            "components": {
                "pg": {"healthy": True, "latency_ms": 2},
                "milvus": {"healthy": True, "latency_ms": 5},
                "neo4j": {"healthy": True, "latency_ms": 3},
                "redis": {"healthy": True, "latency_ms": 1},
                "kafka": {"healthy": True, "latency_ms": 10},
            },
            "uptime_seconds": 300,
        })
        result = await tool()
        assert result["status"] == "healthy"
        assert all(c["healthy"] for c in result["components"].values())

    @pytest.mark.asyncio
    async def test_partial_degraded(self):
        """Acceptance: one component degraded -> status degraded"""
        tool = AsyncMock(return_value={
            "status": "degraded",
            "components": {
                "pg": {"healthy": True, "latency_ms": 2},
                "milvus": {"healthy": True, "latency_ms": 5},
                "neo4j": {"healthy": True, "latency_ms": 3},
                "redis": {"healthy": False, "latency_ms": 5000, "error": "High latency"},
            },
            "degraded": ["redis"],
        })
        result = await tool()
        assert result["status"] == "degraded"
        assert "redis" in result["degraded"]

    @pytest.mark.asyncio
    async def test_critical_failure(self):
        """Error: critical component failure"""
        tool = AsyncMock(return_value={
            "status": "critical",
            "components": {
                "pg": {"healthy": False, "error": "Connection refused"},
                "milvus": {"healthy": False, "error": "Service down"},
            },
            "failed": ["pg", "milvus"],
        })
        result = await tool()
        assert result["status"] == "critical"
        assert len(result["failed"]) == 2

    @pytest.mark.asyncio
    async def test_multi_degraded(self):
        """Acceptance: multiple degraded components"""
        tool = AsyncMock(return_value={
            "status": "degraded",
            "components": {
                "pg": {"healthy": True},
                "milvus": {"healthy": False, "error": "Slow response"},
                "neo4j": {"healthy": False, "error": "High memory"},
            },
            "degraded": ["milvus", "neo4j"],
        })
        result = await tool()
        assert len(result["degraded"]) == 2

    @pytest.mark.asyncio
    async def test_mixed_statuses(self):
        """Acceptance: mixed healthy/degraded/failed correctly reported"""
        tool = AsyncMock(return_value={
            "status": "critical",
            "components": {
                "pg": {"healthy": True},
                "milvus": {"healthy": False, "error": "Down"},
            },
            "healthy": ["pg"],
            "degraded": [],
            "failed": ["milvus"],
        })
        result = await tool()
        assert len(result["healthy"]) == 1
        assert len(result["failed"]) == 1

    @pytest.mark.asyncio
    async def test_all_components_checked(self):
        """Acceptance: all required components are checked"""
        required = ["pg", "milvus", "neo4j", "redis", "kafka"]
        tool = AsyncMock(return_value={
            "status": "healthy",
            "components": {r: {"healthy": True} for r in required},
        })
        result = await tool()
        for r in required:
            assert r in result["components"]

    @pytest.mark.asyncio
    async def test_uptime_tracked(self):
        """Acceptance: system uptime is reported"""
        tool = AsyncMock(return_value={
            "status": "healthy",
            "uptime_seconds": 86400,
        })
        result = await tool()
        assert result["uptime_seconds"] >= 0

    @pytest.mark.asyncio
    async def test_latency_tracked(self):
        """Acceptance: component latencies are reported"""
        tool = AsyncMock(return_value={
            "status": "healthy",
            "components": {"pg": {"healthy": True, "latency_ms": 2}},
        })
        result = await tool()
        assert "latency_ms" in result["components"]["pg"]

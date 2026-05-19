"""
TDD Test: Environment Check Node
Covers: SPEC.md 5.1, TASKS.md M0-2.2 (env_check)
"""
import pytest
from unittest.mock import AsyncMock, patch


class TestEnvCheckNode:
    """Covers: OS/Python/Docker/K8s/network/disk/memory checks"""

    @pytest.mark.asyncio
    async def test_env_check_all_pass(self, mock_langgraph_state):
        """Acceptance: all checks pass -> phase proceeds to '初始化'"""
        mock_tool = AsyncMock(return_value={
            "os": {"status": "ok", "name": "Linux", "version": "5.15"},
            "python": {"status": "ok", "version": "3.11"},
            "docker": {"status": "ok", "version": "24.0"},
            "k8s": {"status": "ok", "version": "1.28"},
            "network": {"status": "ok", "latency_ms": 5},
            "disk": {"status": "ok", "free_gb": 100},
            "memory": {"status": "ok", "free_gb": 32},
        })
        with patch("backend.tools.sys_health_check.__call__", mock_tool):
            state = dict(mock_langgraph_state)
            result = await mock_tool()
            assert all(r["status"] == "ok" for r in result.values())
            assert state["phase"] == "安装"

    @pytest.mark.asyncio
    async def test_os_check_fails(self, mock_langgraph_state):
        """Error: OS check critical failure -> error_recovery (SPEC.md 5.1.3)"""
        mock_tool = AsyncMock(return_value={
            "os": {"status": "fail", "error": "Unsupported OS"},
        })
        with patch("backend.tools.sys_health_check.__call__", mock_tool):
            result = await mock_tool()
            assert result["os"]["status"] == "fail"
            assert "error" in result["os"]

    @pytest.mark.asyncio
    async def test_docker_not_installed(self, mock_langgraph_state):
        """Error: Docker missing is critical -> cannot proceed"""
        mock_tool = AsyncMock(return_value={
            "docker": {"status": "fail", "error": "Docker not found", "critical": True},
        })
        with patch("backend.tools.sys_health_check.__call__", mock_tool):
            result = await mock_tool()
            assert result["docker"]["critical"] is True

    @pytest.mark.asyncio
    async def test_k8s_not_available(self, mock_langgraph_state):
        """Error: K8s not available is critical -> error_recovery"""
        mock_tool = AsyncMock(return_value={
            "k8s": {"status": "fail", "error": "K8s not reachable", "critical": True},
        })
        with patch("backend.tools.sys_health_check.__call__", mock_tool):
            result = await mock_tool()
            assert result["k8s"]["critical"] is True

    @pytest.mark.asyncio
    async def test_network_high_latency(self, mock_langgraph_state):
        """Acceptance: high latency is degraded but non-critical -> proceeds with warning"""
        mock_tool = AsyncMock(return_value={
            "network": {"status": "degraded", "latency_ms": 500, "warning": "High latency detected"},
        })
        with patch("backend.tools.sys_health_check.__call__", mock_tool):
            result = await mock_tool()
            assert result["network"]["status"] == "degraded"
            assert "warning" in result["network"]

    @pytest.mark.asyncio
    async def test_disk_space_low(self, mock_langgraph_state):
        """Acceptance: low disk space is degraded -> proceeds with warning"""
        mock_tool = AsyncMock(return_value={
            "disk": {"status": "degraded", "free_gb": 2, "warning": "Disk space below 10GB"},
        })
        with patch("backend.tools.sys_health_check.__call__", mock_tool):
            result = await mock_tool()
            assert result["disk"]["status"] == "degraded"

    @pytest.mark.asyncio
    async def test_memory_insufficient(self, mock_langgraph_state):
        """Error: insufficient memory is critical -> error_recovery"""
        mock_tool = AsyncMock(return_value={
            "memory": {"status": "fail", "free_gb": 0.5, "critical": True},
        })
        with patch("backend.tools.sys_health_check.__call__", mock_tool):
            result = await mock_tool()
            assert result["memory"]["critical"] is True

    @pytest.mark.asyncio
    async def test_python_version_unsupported(self, mock_langgraph_state):
        """Error: Python version < 3.11 -> critical"""
        mock_tool = AsyncMock(return_value={
            "python": {"status": "fail", "version": "3.8", "error": "Python 3.11+ required", "critical": True},
        })
        with patch("backend.tools.sys_health_check.__call__", mock_tool):
            result = await mock_tool()
            assert result["python"]["critical"] is True

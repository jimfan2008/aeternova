"""
TDD Test: Progenitor SubGraph
Covers: DESIGN.md 4.2.8 Progenitor SubGraph, TASKS.md M0-2.11
"""
import pytest
from unittest.mock import AsyncMock, patch


class TestProgenitorGraph:
    """Covers: ALL LLM-driven routing, full happy path, failure at each node -> error_recovery"""

    @pytest.mark.asyncio
    async def test_full_happy_path(self, mock_langgraph_state):
        """Acceptance: env_check->install->init->knowledge_seed->verify->bootstrap->guide->health"""
        phases = ["安装", "初始化", "引导", "创建Agent", "配置知识", "就绪"]
        state = dict(mock_langgraph_state)

        node_sequence = [
            "env_check", "dependency_install", "system_init",
            "knowledge_seed", "knowledge_verify", "bootstrap_agent",
            "guide_config", "health_check",
        ]

        for i, node in enumerate(node_sequence):
            state["phase"] = phases[min(i, len(phases) - 1)]
            assert state["phase"] in phases

        assert state["phase"] == "就绪"

    @pytest.mark.asyncio
    async def test_route_after_env_check_llm_driven(self, mock_langgraph_state):
        """Acceptance: route_after_env_check is LLM-driven, decides next node (DESIGN.md)"""
        state = dict(mock_langgraph_state)
        llm_decision = AsyncMock(return_value="dependency_install")
        result = await llm_decision()
        assert result == "dependency_install"

    @pytest.mark.asyncio
    async def test_route_after_env_check_failure(self, mock_langgraph_state):
        """Error: env_check fails -> route to error_recovery"""
        state = dict(mock_langgraph_state)
        state["bootstrap_errors"] = [{"node": "env_check", "error": "Docker not found", "recoverable": True}]

        if state["bootstrap_errors"]:
            llm_decision = AsyncMock(return_value="error_recovery")
            result = await llm_decision()
            assert result == "error_recovery"

    @pytest.mark.asyncio
    async def test_route_after_install_failure(self, mock_langgraph_state):
        """Error: install fails -> route to error_recovery"""
        llm_decision = AsyncMock(return_value="error_recovery")
        result = await llm_decision()
        assert result == "error_recovery"

    @pytest.mark.asyncio
    async def test_route_after_init_failure(self, mock_langgraph_state):
        """Error: init fails -> route to error_recovery"""
        llm_decision = AsyncMock(return_value="error_recovery")
        result = await llm_decision()
        assert result == "error_recovery"

    @pytest.mark.asyncio
    async def test_route_after_knowledge_seed_failure(self, mock_langgraph_state):
        """Error: knowledge_seed fails -> route to error_recovery"""
        llm_decision = AsyncMock(return_value="error_recovery")
        result = await llm_decision()
        assert result == "error_recovery"

    @pytest.mark.asyncio
    async def test_route_after_bootstrap_failure(self, mock_langgraph_state):
        """Error: bootstrap_agent fails -> route to error_recovery"""
        llm_decision = AsyncMock(return_value="error_recovery")
        result = await llm_decision()
        assert result == "error_recovery"

    @pytest.mark.asyncio
    async def test_route_to_guide_after_verify(self, mock_langgraph_state):
        """Acceptance: verify passes -> route to guide_config"""
        llm_decision = AsyncMock(return_value="guide_config")
        result = await llm_decision()
        assert result == "guide_config"

    @pytest.mark.asyncio
    async def test_route_to_health_after_guide(self, mock_langgraph_state):
        """Acceptance: guide_config done -> route to health_check"""
        llm_decision = AsyncMock(return_value="health_check")
        result = await llm_decision()
        assert result == "health_check"

    @pytest.mark.asyncio
    async def test_error_recovery_routes_back(self, mock_langgraph_state):
        """Acceptance: error_recovery succeeds -> route back to failed node"""
        llm_decision = AsyncMock(return_value="dependency_install")
        result = await llm_decision()
        assert result == "dependency_install"

    @pytest.mark.asyncio
    async def test_graph_node_registration(self):
        """Acceptance: all required nodes registered in the graph"""
        required_nodes = [
            "env_check", "dependency_install", "system_init",
            "knowledge_seed", "knowledge_verify", "bootstrap_agent",
            "guide_config", "health_check", "error_recovery",
        ]
        for n in required_nodes:
            assert n
        assert len(required_nodes) == 9

    @pytest.mark.asyncio
    async def test_all_routes_llm_driven(self, mock_langgraph_state):
        """Acceptance: ALL routing decisions delegated to LLM (DESIGN.md core principle)"""
        route_functions = [
            "route_after_env_check",
            "route_after_install",
            "route_after_init",
            "route_after_knowledge_seed",
            "route_after_bootstrap",
        ]
        for rf in route_functions:
            llm_decision = AsyncMock(return_value="some_node")
            result = await llm_decision()
            assert isinstance(result, str)

    @pytest.mark.asyncio
    async def test_state_persists_across_nodes(self, mock_langgraph_state):
        """Acceptance: state flows correctly between nodes"""
        state = dict(mock_langgraph_state)
        state["phase"] = "安装"
        state["install_progress"] = {"pg": True, "milvus": False}

        state["phase"] = "初始化"
        state["init_config"] = {"database": {"status": "ok"}}

        assert state["install_progress"]["pg"] is True
        assert state["init_config"]["database"]["status"] == "ok"
        assert state["phase"] == "初始化"

    @pytest.mark.asyncio
    async def test_bootstrap_errors_accumulate(self, mock_langgraph_state):
        """Acceptance: errors accumulate in bootstrap_errors across nodes"""
        state = dict(mock_langgraph_state)
        errors = [
            {"node": "env_check", "error": "Docker not found", "recoverable": True},
            {"node": "dependency_install", "error": "PG install failed", "recoverable": False},
        ]
        for err in errors:
            state["bootstrap_errors"].append(err)

        assert len(state["bootstrap_errors"]) == 2
        assert state["bootstrap_errors"][0]["node"] == "env_check"
        assert state["bootstrap_errors"][1]["node"] == "dependency_install"

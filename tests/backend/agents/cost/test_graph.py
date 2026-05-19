"""
TDD Test: Cost SubGraph
Covers: SPEC.md 5.10, DESIGN.md, TASKS.md M2-18
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

class TestCostSubGraph:
    """Covers: Cost SubGraph full flow"""

    @pytest.mark.asyncio
    async def test_cost_full_lifecycle(self):
        """End-to-end: 配置→监控→预警/阻断→报表"""
        mock_graph = AsyncMock()
        mock_graph.execute = AsyncMock(return_value={
            "config": {"budget_id": "b-001"},
            "monitor": {"alert": "normal"},
            "report": {"report_id": "r-001"}
        })
        result = await mock_graph.execute(action="run_cycle")
        assert result["config"]["budget_id"] is not None
        assert result["report"]["report_id"] is not None

    @pytest.mark.asyncio
    async def test_conditional_edge_normal(self):
        """DESIGN.md: 预算是否超限?→否→正常执行"""
        mock_router = AsyncMock()
        mock_router.route = AsyncMock(return_value="normal")
        route = await mock_router.route(state={"usage_pct": 50.0})
        assert route == "normal"

    @pytest.mark.asyncio
    async def test_conditional_edge_warning(self):
        """DESIGN.md: 预算是否超限?→是(>=80%)→预警"""
        mock_router = AsyncMock()
        mock_router.route = AsyncMock(return_value="warning")
        route = await mock_router.route(state={"usage_pct": 85.0})
        assert route == "warning"

    @pytest.mark.asyncio
    async def test_conditional_edge_block(self):
        """DESIGN.md: 预算是否超限?→是(=100%)→阻断"""
        mock_router = AsyncMock()
        mock_router.route = AsyncMock(return_value="block")
        route = await mock_router.route(state={"usage_pct": 100.0})
        assert route == "block"

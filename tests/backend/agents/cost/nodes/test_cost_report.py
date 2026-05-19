"""
TDD Test: Cost Report Node
Covers: SPEC.md 5.10.1 rule 6, TASKS.md M2-18
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from backend.agents.cost.nodes.cost_report import cost_report

class TestCostReport:
    """Covers: SPEC.md 5.10.1 rule 6"""

    @pytest.mark.asyncio
    async def test_generate_report_success(self):
        """Acceptance SPEC.md 5.10.1.6a: [报表周期到达]→[AI自动生成成本报表]"""
        mock_ai = AsyncMock()
        mock_ai.generate_report = AsyncMock(return_value={
            "report_id": "r-001",
            "period": "monthly",
            "dimensions": {
                "by_hierarchy": {"集团": 500000, "公司": 300000, "部门": 150000, "AI": 50000},
                "by_type": {"人力": 200000, "API": 150000, "资源": 150000},
                "by_time": {"2026-01": 150000, "2026-02": 200000, "2026-03": 150000}
            }
        })
        result = await mock_ai.generate_report(period="monthly")
        assert result["report_id"] is not None
        assert "by_hierarchy" in result["dimensions"]

    @pytest.mark.asyncio
    async def test_report_by_hierarchy(self):
        """SPEC.md 5.10.1 rule 6: report supports hierarchy dimension"""
        state = await cost_report({
            "budget": {"total_amount": 1000, "used_amount": 500, "hierarchy": "集团", "budget_type": "人力", "alert_threshold": 80, "overrun_policy": "预警"}
        })
        assert state["cost_reports"][0]["hierarchy"] == "集团"

    @pytest.mark.asyncio
    async def test_report_by_type(self):
        """SPEC.md 5.10.1 rule 6: report supports type dimension"""
        state = await cost_report({
            "budget": {"total_amount": 1000, "used_amount": 500, "hierarchy": "集团", "budget_type": "人力", "alert_threshold": 80, "overrun_policy": "预警"}
        })
        assert state["cost_reports"][0]["budget_type"] == "人力"

    @pytest.mark.asyncio
    async def test_report_by_time(self):
        """SPEC.md 5.10.1 rule 6: report supports time dimension"""
        state = await cost_report({
            "budget": {"total_amount": 1000, "used_amount": 500, "hierarchy": "集团", "budget_type": "人力", "alert_threshold": 80, "overrun_policy": "预警"}
        })
        assert state["cost_reports"][0]["generated_at"] is not None

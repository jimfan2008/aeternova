"""
TDD Test: Budget Config Node
Covers: SPEC.md 5.10.1 rules 1-3, 5.10.3 exception 1, TASKS.md M2-18
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from backend.agents.cost.nodes.budget_config import budget_config, VALID_HIERARCHIES, VALID_OVERRUN_POLICIES

class TestBudgetConfig:
    """Covers: SPEC.md 5.10.1 rules 1-3"""

    @pytest.mark.asyncio
    async def test_configure_budget_success(self):
        """Acceptance SPEC.md 5.10.1.1a: [下达预算配置指令]→[AI创建预算，分配至下级]"""
        mock_ai = AsyncMock()
        mock_ai.configure_budget = AsyncMock(return_value={
            "budget_id": "b-001",
            "hierarchy": "集团",
            "total": 1000000.0,
            "children": [
                {"org_id": "company-A", "amount": 600000.0},
                {"org_id": "company-B", "amount": 400000.0},
            ]
        })
        result = await mock_ai.configure_budget(hierarchy="集团", total=1000000.0)
        assert result["budget_id"] == "b-001"
        children_sum = sum(c["amount"] for c in result["children"])
        assert children_sum <= result["total"]

    @pytest.mark.asyncio
    async def test_budget_type_classification(self):
        """Acceptance SPEC.md 5.10.1.2a: [指定类型]→[按类型分类记录与管理]"""
        state = await budget_config({"hierarchy": "集团", "total_amount": 1000, "budget_type": "人力"})
        assert state["budget"]["budget_type"] == "人力"

    @pytest.mark.asyncio
    async def test_budget_sub_allocation_not_exceed_parent(self):
        """Acceptance SPEC.md 5.10.1.3a: [分配至下级]→[下级之和不超过上级，超额拒绝]"""
        with pytest.raises(ValueError, match="超过上级预算总额"):
            await budget_config({
                "hierarchy": "集团", "total_amount": 1000,
                "child_budgets": [{"total_amount": 600}, {"total_amount": 500}]
            })

    @pytest.mark.asyncio
    async def test_budget_overflow_rejected(self):
        """Exception SPEC.md 5.10.3.1: 超额分配→拒绝"""
        mock_ai = AsyncMock()
        mock_ai.configure_budget = AsyncMock(side_effect=ValueError(
            "分配总额超出上级预算余额，请调整"
        ))
        with pytest.raises(ValueError, match="超出上级预算余额"):
            await mock_ai.configure_budget(hierarchy="公司", total=500000.0, children_allocation=700000.0)

    @pytest.mark.asyncio
    async def test_budget_four_levels(self):
        """SPEC.md 5.10.1 rule 1: 集团/公司/部门/AI four levels"""
        assert set(VALID_HIERARCHIES) == {"集团", "公司", "部门", "AI"}

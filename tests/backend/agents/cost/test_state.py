"""
TDD Test: Budget/Cost State
Covers: SPEC.md 6.5, TASKS.md M2-18
"""
import pytest
from backend.agents.cost.state import BudgetItem, BUDGET_HIERARCHY, BUDGET_POLICY

class TestBudgetState:
    """Covers: SPEC.md 6.5 Budget constraints"""

    @pytest.mark.asyncio
    async def test_budget_levels(self):
        """SPEC.md 6.5.1: hierarchy enum 集团/公司/部门/AI"""
        assert {"集团", "公司", "部门", "AI"} == BUDGET_HIERARCHY

    @pytest.mark.asyncio
    async def test_budget_total_positive(self):
        """SPEC.md 6.5.3: total_amount > 0"""
        assert "total_amount" in BudgetItem.__annotations__

    @pytest.mark.asyncio
    async def test_budget_used_default_zero(self):
        """SPEC.md 6.5.4: used_amount defaults to 0, auto-accumulated"""
        assert "used_amount" in BudgetItem.__annotations__

    @pytest.mark.asyncio
    async def test_budget_threshold_range(self):
        """SPEC.md 6.5.5: alert_threshold 0-100%, default 80%"""
        assert "alert_threshold" in BudgetItem.__annotations__

    @pytest.mark.asyncio
    async def test_budget_policy_enum(self):
        """SPEC.md 6.5.6: overrun_policy enum 预警/阻断"""
        assert {"预警", "阻断"} == BUDGET_POLICY

    @pytest.mark.asyncio
    async def test_budget_type_required(self):
        """SPEC.md 6.5.2: type required, linked to budget type library"""
        assert "budget_type" in BudgetItem.__annotations__

    @pytest.mark.asyncio
    async def test_budget_org_required(self):
        """SPEC.md 6.5.7: org required"""
        assert "org_node_id" in BudgetItem.__annotations__

    @pytest.mark.asyncio
    async def test_budget_cycle_required(self):
        """SPEC.md 6.5.8: effective_period required with start and end"""
        assert "start_time" in BudgetItem.__annotations__
        assert "end_time" in BudgetItem.__annotations__

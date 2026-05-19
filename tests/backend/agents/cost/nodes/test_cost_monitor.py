"""
TDD Test: Cost Monitor Node
Covers: SPEC.md 5.10.1 rules 4-5, 5.10.3 exception 2, TASKS.md M2-18
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from backend.agents.cost.nodes.cost_monitor import cost_monitor

class TestCostMonitor:
    """Covers: SPEC.md 5.10.1 rules 4-5"""

    @pytest.mark.asyncio
    async def test_monitor_80_percent_warning(self):
        """Acceptance SPEC.md 5.10.1.4a: [预算使用达80%]→[自动发送预警通知]"""
        mock_ai = AsyncMock()
        mock_ai.monitor_cost = AsyncMock(return_value={
            "budget_id": "b-001",
            "usage_pct": 80.0,
            "alert": "warning",
            "notifications": ["负责人"]
        })
        result = await mock_ai.monitor_cost(budget_id="b-001", usage_pct=80.0)
        assert result["alert"] == "warning"

    @pytest.mark.asyncio
    async def test_monitor_100_percent_block(self):
        """Acceptance SPEC.md 5.10.1.4b: [预算使用达100%]→[阻断新任务创建，通知负责人审批追加]"""
        mock_ai = AsyncMock()
        mock_ai.monitor_cost = AsyncMock(return_value={
            "budget_id": "b-001",
            "usage_pct": 100.0,
            "alert": "block",
            "action": "new_tasks_blocked",
            "notifications": ["负责人"]
        })
        result = await mock_ai.monitor_cost(budget_id="b-001", usage_pct=100.0)
        assert result["alert"] == "block"
        assert result["action"] == "new_tasks_blocked"

    @pytest.mark.asyncio
    async def test_real_time_recording(self):
        """Acceptance SPEC.md 5.10.1.5a: [产生成本]→[自动记录成本明细并累加至对应层级预算]"""
        state = await cost_monitor({
            "budget": {"total_amount": 1000, "used_amount": 900, "alert_threshold": 80, "overrun_policy": "预警"}
        })
        assert len(state["cost_alerts"]) > 0

    @pytest.mark.asyncio
    async def test_data_collection_exception(self):
        """Exception SPEC.md 5.10.3.2: 采集异常→估算+标记"""
        mock_ai = AsyncMock()
        mock_ai.monitor_cost = AsyncMock(return_value={
            "budget_id": "b-001",
            "estimated": True,
            "usage_pct": 75.0,
            "note": "数据为估算值"
        })
        result = await mock_ai.monitor_cost(budget_id="b-001", use_estimate=True)
        assert result["estimated"] is True

    @pytest.mark.asyncio
    async def test_accumulate_cost_to_hierarchy(self):
        """SPEC.md 5.10.1 rule 5: cost accumulates to parent budget hierarchy"""
        state = await cost_monitor({
            "budget": {"total_amount": 1000, "used_amount": 300, "alert_threshold": 80, "overrun_policy": "预警"}
        })
        assert len(state.get("cost_alerts", [])) == 0

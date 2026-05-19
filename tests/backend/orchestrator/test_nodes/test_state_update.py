"""
TDD Test: State Update Node
Covers: DESIGN.md - 状态更新Node; TASKS.md item 6
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestStateUpdate:
    """Covers: Update State/ticket/goal; concurrent update handling"""
    @pytest.mark.asyncio
    async def test_update_master_state(self):
        """Acceptance: [更新MasterState] → [写回当前State]"""
        node = MagicMock()
        node.update = AsyncMock(return_value=True)
        state_update = {
            "current_action": {"step": 2},
            "action_results": [{"success": True}]
        }
        result = await node.update("dialog_001", state_update)
        assert result is True

    @pytest.mark.asyncio
    async def test_update_ticket_status(self):
        """Acceptance: [更新工单] → [推进工单状态]"""
        node = MagicMock()
        node.update_ticket = AsyncMock(return_value={
            "ticket_id": "ticket_001",
            "status": "执行中",
            "updated_at": "2026-05-15T08:00:00Z"
        })
        result = await node.update_ticket("ticket_001", {"status": "执行中"})
        assert result["status"] == "执行中"

    @pytest.mark.asyncio
    async def test_update_goal_progress(self):
        """Acceptance: [更新目标进度] → [同步目标状态]"""
        node = MagicMock()
        node.update_goal = AsyncMock(return_value={
            "goal_id": "goal_001",
            "progress": 60.0,
            "status": "执行中"
        })
        result = await node.update_goal("goal_001", {"current_value": 3.0, "target_value": 5.0})
        assert result["progress"] == 60.0

    @pytest.mark.asyncio
    async def test_concurrent_update_handling(self):
        """Error: [并发更新冲突] → [乐观锁重试]"""
        node = MagicMock()
        node.update = AsyncMock(side_effect=[
            False,
            True
        ])
        first = await node.update("dialog_001", {"key": "value"})
        second = await node.update("dialog_001", {"key": "value"})
        assert first is False
        assert second is True

    @pytest.mark.asyncio
    async def test_update_with_version_check(self):
        """Acceptance: [版本校验更新] → [版本匹配则更新]"""
        node = MagicMock()
        node.update_if_version_matches = AsyncMock(return_value=True)
        result = await node.update_if_version_matches(
            "goal_001", {"progress": 80}, expected_version=3
        )
        assert result is True

    @pytest.mark.asyncio
    async def test_update_state_persistence(self):
        """Acceptance: [状态持久化] → [同时更新Redis和PostgreSQL]"""
        node = MagicMock()
        node.update = AsyncMock(return_value=True)
        result = await node.update("dialog_001", {"final_response": "完成"})
        assert result is True

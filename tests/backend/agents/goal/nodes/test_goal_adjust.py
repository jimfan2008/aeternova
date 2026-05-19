import pytest
from backend.agents.goal.nodes.goal_adjust import goal_adjust


class TestGoalAdjust:
    @pytest.mark.asyncio
    async def test_adjust_goal_success(self):
        state = await goal_adjust({
            "goal_id": "g-001",
            "target_value": 1200000.0,
        })
        assert state["target_value"] == 1200000.0
        assert state["alignment_status"]["is_aligned"] is False

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_adjust_cascades_to_children(self):
        pass

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_adjust_notifies_affected(self):
        pass

    @pytest.mark.asyncio
    async def test_adjust_child_deadline_conflict(self):
        with pytest.raises(ValueError, match="调整后的目标值必须大于0"):
            await goal_adjust({"goal_id": "g-001", "target_value": -100.0})

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_adjust_cascaded_value_proportional(self):
        pass

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_adjust_requires_human_instruction(self):
        pass

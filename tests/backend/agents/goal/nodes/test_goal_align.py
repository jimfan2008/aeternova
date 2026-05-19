import pytest
from backend.agents.goal.nodes.goal_align import goal_align


class TestGoalAlign:
    @pytest.mark.asyncio
    async def test_alignment_check_passes(self):
        state = await goal_align({
            "target_value": 1000000.0,
            "decomposition_plan": [
                {"target_value": 500000.0},
                {"target_value": 300000.0},
                {"target_value": 200000.0},
            ],
        })
        assert state["alignment_status"]["is_aligned"] is True

    @pytest.mark.asyncio
    async def test_alignment_deviation_detected(self):
        state = await goal_align({
            "target_value": 1000000.0,
            "decomposition_plan": [
                {"target_value": 400000.0},
                {"target_value": 300000.0},
                {"target_value": 200000.0},
            ],
        })
        assert state["alignment_status"]["is_aligned"] is False
        assert state["alignment_status"]["deviation"] > 0

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_alignment_notifies_superior(self):
        pass

    @pytest.mark.asyncio
    async def test_alignment_direction_consistency(self):
        state = await goal_align({
            "target_value": 1000000.0,
            "decomposition_plan": [
                {"target_value": 500000.0},
                {"target_value": 500000.0},
            ],
        })
        assert state["alignment_status"]["is_aligned"] is True

    @pytest.mark.asyncio
    async def test_alignment_numeric_consistency(self):
        state = await goal_align({
            "target_value": 1000000.0,
            "decomposition_plan": [
                {"target_value": 600000.0},
                {"target_value": 300000.0},
            ],
        })
        assert state["alignment_status"]["is_aligned"] is False
        assert state["alignment_status"]["deviation"] == 10.0

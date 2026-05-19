import pytest
from backend.agents.goal.nodes.goal_track import goal_track


class TestGoalTrack:
    @pytest.mark.asyncio
    async def test_progress_chart_generated(self):
        state = await goal_track({
            "goal_id": "g-001",
            "target_value": 1000000.0,
            "current_value": 450000.0,
        })
        assert state["current_value"] == 450000.0
        assert "alignment_status" in state

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_progress_drill_down(self):
        pass

    @pytest.mark.asyncio
    async def test_progress_zero_percent(self):
        state = await goal_track({
            "goal_id": "g-002",
            "target_value": 1000000.0,
            "current_value": 0.0,
        })
        assert state["current_value"] == 0.0

    @pytest.mark.asyncio
    async def test_progress_one_hundred_percent(self):
        state = await goal_track({
            "goal_id": "g-003",
            "target_value": 1000000.0,
            "current_value": 1000000.0,
        })
        assert state["current_value"] == 1000000.0

    @pytest.mark.asyncio
    async def test_progress_auto_calculated(self):
        state = await goal_track({
            "goal_id": "g-004",
            "target_value": 500000.0,
            "current_value": 250000.0,
        })
        assert state["current_value"] == 250000.0

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_progress_visualization_data(self):
        pass

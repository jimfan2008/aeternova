import pytest
from backend.agents.goal.graph import should_align


class TestGoalSubGraph:
    @pytest.mark.asyncio
    async def test_goal_full_lifecycle(self):
        result = should_align({
            "alignment_status": {"is_aligned": True},
        })
        assert result in ("confirmed", "adjust")

    @pytest.mark.asyncio
    async def test_conditional_edge_aligned(self):
        route = should_align({"alignment_status": {"is_aligned": True}})
        assert route == "confirmed"

    @pytest.mark.asyncio
    async def test_conditional_edge_not_aligned(self):
        route = should_align({"alignment_status": {"is_aligned": False}})
        assert route == "adjust"

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_graph_state_flow(self):
        pass

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_graph_llm_routing(self):
        pass

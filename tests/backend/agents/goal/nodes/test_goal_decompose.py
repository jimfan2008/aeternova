import pytest
from backend.agents.goal.nodes.goal_decompose import goal_decompose


class TestGoalDecompose:
    @pytest.mark.asyncio
    async def test_decompose_goal_success(self):
        state = await goal_decompose({
            "goal_id": "g-001",
            "goal_hierarchy": "集团",
            "target_value": 1000000.0,
        })
        children = state["decomposition_plan"]
        assert len(children) > 0
        children_sum = sum(c["target_value"] for c in children)
        assert abs(children_sum - 1000000.0) < 0.01

    @pytest.mark.asyncio
    async def test_decompose_preserves_hierarchy(self):
        state = await goal_decompose({
            "goal_id": "g-001",
            "goal_hierarchy": "集团",
            "target_value": 1000000.0,
        })
        for child in state["decomposition_plan"]:
            assert child["hierarchy"] == "公司"

    @pytest.mark.asyncio
    async def test_decompose_children_sum_equals_parent(self):
        state = await goal_decompose({
            "goal_id": "g-002",
            "goal_hierarchy": "公司",
            "target_value": 500000.0,
        })
        children_sum = sum(c["target_value"] for c in state["decomposition_plan"])
        assert abs(children_sum - 500000.0) < 0.01

    @pytest.mark.asyncio
    async def test_decompose_alignment_bias(self):
        with pytest.raises(ValueError, match="无法继续拆解"):
            await goal_decompose({
                "goal_id": "g-002",
                "goal_hierarchy": "AI",
                "target_value": 100000.0,
            })

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_decompose_generates_adjustment_suggestion(self):
        pass

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_decompose_llm_reasoning(self):
        pass

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_decompose_references_history(self):
        pass

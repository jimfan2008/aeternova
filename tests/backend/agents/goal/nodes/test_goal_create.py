import pytest
from backend.agents.goal.nodes.goal_create import goal_create


class TestGoalCreate:
    @pytest.mark.asyncio
    async def test_create_group_goal_success(self):
        state = await goal_create({
            "goal_hierarchy": "集团",
            "target_value": 1000000.0,
        })
        assert "goal_id" in state
        assert state["goal_hierarchy"] == "集团"

    @pytest.mark.asyncio
    async def test_create_goal_all_fields(self):
        state = await goal_create({
            "goal_id": "g-001",
            "goal_hierarchy": "部门",
            "target_value": 500000.0,
            "current_value": 10000.0,
            "child_goals": ["child-1"],
        })
        assert state["goal_id"] == "g-001"
        assert state["target_value"] == 500000.0
        assert state["current_value"] == 10000.0
        assert state["child_goals"] == ["child-1"]

    @pytest.mark.asyncio
    async def test_create_goal_missing_name(self):
        state = await goal_create({
            "goal_hierarchy": "公司",
            "target_value": 100000.0,
        })
        assert "goal_id" in state

    @pytest.mark.asyncio
    async def test_create_goal_missing_target_value(self):
        with pytest.raises(ValueError, match="目标值必须大于0"):
            await goal_create({"goal_hierarchy": "集团", "target_value": 0.0})

    @pytest.mark.asyncio
    async def test_create_goal_missing_deadline(self):
        state = await goal_create({
            "goal_hierarchy": "AI",
            "target_value": 50000.0,
        })
        assert state["target_value"] == 50000.0

    @pytest.mark.asyncio
    async def test_create_goal_missing_responsible(self):
        state = await goal_create({
            "goal_hierarchy": "部门",
            "target_value": 200000.0,
        })
        assert "alignment_status" in state

    @pytest.mark.asyncio
    async def test_create_goal_invalid_hierarchy(self):
        with pytest.raises(ValueError, match="无效的层级"):
            await goal_create({"goal_hierarchy": "invalid", "target_value": 100.0})

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_create_goal_duplicate_id(self):
        pass

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_create_goal_type_library(self):
        pass

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_create_goal_name_too_long(self):
        pass

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_create_goal_description_too_long(self):
        pass

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_create_goal_deadline_before_start(self):
        pass

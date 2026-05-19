import pytest
from backend.agents.process.nodes.process_design import process_design


class TestProcessDesign:
    @pytest.mark.asyncio
    async def test_design_process_success(self):
        state = await process_design({
            "goal_alignment": "g-001",
        })
        assert "process_id" in state
        assert state["current_node"] == "start"

    @pytest.mark.asyncio
    async def test_design_process_no_goal_rejected(self):
        with pytest.raises(ValueError, match="流程必须关联至少一个目标"):
            await process_design({"goal_alignment": ""})

    @pytest.mark.asyncio
    async def test_design_node_config(self):
        state = await process_design({
            "goal_alignment": "g-001",
            "process_graph": {
                "nodes": [{"id": "n1"}, {"id": "n2"}],
                "edges": [],
                "triggers": [],
            },
        })
        assert len(state["process_graph"]["nodes"]) == 2

    @pytest.mark.asyncio
    async def test_design_trigger_condition(self):
        state = await process_design({
            "goal_alignment": "g-001",
            "process_graph": {
                "nodes": [],
                "edges": [],
                "triggers": [{"event": "on_create"}],
            },
        })
        assert len(state["process_graph"]["triggers"]) == 1

    @pytest.mark.asyncio
    async def test_design_routing_rules(self):
        state = await process_design({
            "goal_alignment": "g-001",
            "process_graph": {
                "nodes": [],
                "edges": [{"from": "n1", "to": "n2"}],
                "triggers": [],
            },
        })
        assert len(state["process_graph"]["edges"]) == 1

    @pytest.mark.asyncio
    async def test_design_ai_driven_config(self):
        state = await process_design({
            "goal_alignment": "g-001",
            "execution_context": {"model": "gpt-4"},
        })
        assert state["execution_context"]["model"] == "gpt-4"

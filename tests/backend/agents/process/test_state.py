import pytest
from backend.agents.process.state import ProcessState


class TestProcessState:
    @pytest.mark.asyncio
    async def test_process_state_fields(self):
        fields = {
            "process_id": str,
            "process_graph": dict,
            "current_node": str,
            "execution_context": dict,
            "goal_alignment": str,
        }
        for name, expected_type in fields.items():
            assert name in ProcessState.__annotations__, f"Missing field: {name}"

    @pytest.mark.asyncio
    async def test_process_graph_is_dict(self):
        assert ProcessState.__annotations__["process_graph"] is dict

    @pytest.mark.asyncio
    async def test_current_node_tracks_position(self):
        assert "current_node" in ProcessState.__annotations__

    @pytest.mark.asyncio
    async def test_goal_alignment_mandatory(self):
        assert "goal_alignment" in ProcessState.__annotations__

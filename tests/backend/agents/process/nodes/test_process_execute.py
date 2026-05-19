import pytest
from backend.agents.process.nodes.process_execute import process_execute


class TestProcessExecute:
    @pytest.mark.asyncio
    async def test_execute_process_success(self):
        state = await process_execute({
            "process_id": "p-001",
            "current_node": "n1",
            "process_graph": {
                "nodes": [{"id": "n1", "type": "auto"}],
                "edges": [],
                "triggers": [],
            },
        })
        assert "execution_context" in state

    @pytest.mark.asyncio
    async def test_execute_auto_driven(self):
        state = await process_execute({
            "process_id": "p-001",
            "current_node": "n1",
            "process_graph": {
                "nodes": [{"id": "n1", "type": "auto"}],
                "edges": [],
                "triggers": [],
            },
        })
        assert state["execution_context"].get("last_executed") == "n1"

    @pytest.mark.asyncio
    async def test_execute_tracks_node_results(self):
        state = await process_execute({
            "process_id": "p-001",
            "current_node": "n1",
            "process_graph": {
                "nodes": [{"id": "n1", "type": "auto"}],
                "edges": [],
                "triggers": [],
            },
        })
        assert "last_executed" in state["execution_context"]

    @pytest.mark.asyncio
    async def test_execute_maintains_context(self):
        state = await process_execute({
            "process_id": "p-001",
            "current_node": "n1",
            "process_graph": {
                "nodes": [{"id": "n1", "type": "auto"}],
                "edges": [],
                "triggers": [],
            },
            "execution_context": {"existing": "data"},
        })
        assert state["execution_context"]["existing"] == "data"

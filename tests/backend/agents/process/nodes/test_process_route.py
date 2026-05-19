import pytest
from backend.agents.process.nodes.process_route import process_route


class TestProcessRoute:
    @pytest.mark.asyncio
    async def test_route_sequential(self):
        state = await process_route({
            "current_node": "n1",
            "process_graph": {
                "nodes": [],
                "edges": [{"from": "n1", "to": "n2", "type": "serial"}],
                "triggers": [],
            },
        })
        assert state["current_node"] == "n2"

    @pytest.mark.asyncio
    async def test_route_parallel(self):
        state = await process_route({
            "current_node": "n1",
            "process_graph": {
                "nodes": [],
                "edges": [{"from": "n1", "to": "n2", "type": "parallel"}],
                "triggers": [],
            },
        })
        assert state["current_node"] == "n2"

    @pytest.mark.asyncio
    async def test_route_branch(self):
        state = await process_route({
            "current_node": "n1",
            "process_graph": {
                "nodes": [],
                "edges": [{"from": "n1", "to": "n2", "type": "branch", "rejection": False}],
                "triggers": [],
            },
        })
        assert state["current_node"] == "n2"

    @pytest.mark.asyncio
    async def test_route_merge(self):
        state = await process_route({
            "current_node": "n1",
            "process_graph": {
                "nodes": [],
                "edges": [{"from": "n1", "to": "n2", "type": "serial"}],
                "triggers": [],
            },
        })
        assert state["current_node"] == "n2"

    @pytest.mark.asyncio
    async def test_route_reject(self):
        state = await process_route({
            "current_node": "n1",
            "process_graph": {
                "nodes": [],
                "edges": [{"from": "n1", "to": "n2", "type": "branch", "rejection": True, "rejection_target": "n3"}],
                "triggers": [],
            },
        })
        assert state["current_node"] == "n3"

    @pytest.mark.asyncio
    async def test_route_skip(self):
        state = await process_route({
            "current_node": "n1",
            "process_graph": {
                "nodes": [],
                "edges": [{"from": "n1", "to": "end", "type": "serial"}],
                "triggers": [],
            },
        })
        assert state["current_node"] == "end"

    @pytest.mark.asyncio
    async def test_route_llm_reasoning(self):
        state = await process_route({
            "current_node": "n1",
            "process_graph": {
                "nodes": [],
                "edges": [{"from": "n1", "to": "n2", "type": "serial"}],
                "triggers": [],
            },
        })
        assert state["execution_context"]["route_type"] == "serial"

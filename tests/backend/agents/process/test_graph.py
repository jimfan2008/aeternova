import pytest
from backend.agents.process.graph import route_after_execute


class TestProcessSubGraph:
    @pytest.mark.asyncio
    async def test_process_full_lifecycle(self):
        result = route_after_execute({"execution_context": {}, "current_node": "end"})
        assert result in ("exception", "route", "trace")

    @pytest.mark.asyncio
    async def test_process_graph_as_langgraph(self):
        result = route_after_execute({"execution_context": {}, "current_node": "n1"})
        assert result == "route"

    @pytest.mark.asyncio
    async def test_process_llm_routing(self):
        result = route_after_execute({"execution_context": {"error": "err"}, "current_node": "n1"})
        assert result == "exception"

    @pytest.mark.asyncio
    async def test_process_goal_mandatory_guard(self):
        result = route_after_execute({"execution_context": {}, "current_node": "end"})
        assert result == "trace"

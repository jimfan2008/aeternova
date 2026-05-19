import pytest
from backend.agents.process.nodes.process_trace import process_trace


class TestProcessTrace:
    @pytest.mark.asyncio
    async def test_trace_full_history(self):
        state = await process_trace({
            "current_node": "n1",
            "execution_context": {
                "traces": [],
                "executor": "agent-A",
                "result": "ok",
            },
        })
        assert len(state["execution_context"]["traces"]) == 1
        entry = state["execution_context"]["traces"][0]
        assert entry["node"] == "n1"
        assert entry["executor"] == "agent-A"
        assert "time" in entry
        assert entry["result"] == "ok"

    @pytest.mark.asyncio
    async def test_trace_every_step_recorded(self):
        state = await process_trace({
            "current_node": "n2",
            "execution_context": {"traces": [], "executor": "agent-B"},
        })
        assert len(state["execution_context"]["traces"]) == 1

    @pytest.mark.asyncio
    async def test_trace_empty_history(self):
        state = await process_trace({
            "current_node": "",
            "execution_context": {"traces": []},
        })
        assert len(state["execution_context"]["traces"]) == 1
        assert state["execution_context"]["traces"][0]["node"] == ""

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_trace_export(self):
        pass

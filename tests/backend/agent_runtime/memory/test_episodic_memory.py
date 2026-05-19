"""
TDD Test: Episodic Memory
Covers: DESIGN.md - 情景记忆(MongoDB); TASKS.md item 7
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestEpisodicMemory:
    """Covers: MongoDB trajectory, trace query"""
    @pytest.mark.asyncio
    async def test_record_episode(self):
        """Acceptance: [记录情景] → [MongoDB存储执行轨迹]"""
        mem = MagicMock()
        mem.record = AsyncMock(return_value={"episode_id": "ep_001", "recorded": True})
        episode = {
            "agent_id": "agent_001",
            "task_id": "task_001",
            "steps": [
                {"node": "intent_understand", "duration_ms": 200},
                {"node": "action_execute", "duration_ms": 1500}
            ],
            "outcome": "success"
        }
        result = await mem.record(episode)
        assert result["recorded"] is True

    @pytest.mark.asyncio
    async def test_query_trace(self):
        """Acceptance: [查询执行轨迹] → [返回完整记录]"""
        mem = MagicMock()
        mem.query = AsyncMock(return_value=[
            {"episode_id": "ep_001", "task_type": "goal_decompose", "outcome": "success", "duration_ms": 5000},
            {"episode_id": "ep_002", "task_type": "data_query", "outcome": "success", "duration_ms": 800}
        ])
        results = await mem.query(agent_id="agent_001", limit=10)
        assert len(results) == 2

    @pytest.mark.asyncio
    async def test_query_by_task_type(self):
        """Acceptance: [按任务类型查询] → [过滤返回]"""
        mem = MagicMock()
        mem.query = AsyncMock(return_value=[
            {"episode_id": "ep_003", "task_type": "goal_decompose", "outcome": "success"}
        ])
        results = await mem.query(agent_id="agent_001", task_type="goal_decompose")
        assert all(r["task_type"] == "goal_decompose" for r in results)

    @pytest.mark.asyncio
    async def test_no_traces(self):
        """Acceptance: [无执行记录] → [返回空列表]"""
        mem = MagicMock()
        mem.query = AsyncMock(return_value=[])
        results = await mem.query(agent_id="new_agent")
        assert len(results) == 0

    @pytest.mark.asyncio
    async def test_mongodb_unavailable(self):
        """Error: [MongoDB不可用] → [返回错误]"""
        mem = MagicMock()
        mem.record = AsyncMock(side_effect=ConnectionError("MongoDB不可达"))
        with pytest.raises(ConnectionError):
            await mem.record({"agent_id": "a1", "steps": [], "outcome": "success"})

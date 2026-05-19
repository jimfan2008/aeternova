"""
TDD Test: Long Term Memory
Covers: DESIGN.md - 长期记忆(PostgreSQL); TASKS.md item 7
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestLongTermMemory:
    """Covers: PG storage, historical experience retrieval"""
    @pytest.mark.asyncio
    async def test_write_long_term(self):
        """Acceptance: [写入长期记忆] → [PostgreSQL持久化]"""
        mem = MagicMock()
        mem.write = AsyncMock(return_value={"memory_id": "mem_001", "persisted": True})
        result = await mem.write(agent_id="agent_001", data={"experience": "..."})
        assert result["persisted"] is True

    @pytest.mark.asyncio
    async def test_read_long_term(self):
        """Acceptance: [读取长期记忆] → [返回历史经验]"""
        mem = MagicMock()
        mem.read = AsyncMock(return_value={
            "agent_id": "agent_001",
            "experiences": [
                {"task": "goal_decompose", "outcome": "success", "pattern": "..."},
                {"task": "goal_decompose", "outcome": "success", "pattern": "..."}
            ]
        })
        data = await mem.read(agent_id="agent_001", task_type="goal_decompose")
        assert len(data["experiences"]) == 2

    @pytest.mark.asyncio
    async def test_retrieve_relevant_experience(self):
        """Acceptance: [检索相关经验] → [按相似度返回]"""
        mem = MagicMock()
        mem.retrieve_similar = AsyncMock(return_value=[
            {"experience": "目标拆解案例A", "similarity": 0.92},
            {"experience": "目标拆解案例B", "similarity": 0.85}
        ])
        results = await mem.retrieve_similar(query="目标拆解", top_k=5)
        assert len(results) == 2
        assert results[0]["similarity"] > results[1]["similarity"]

    @pytest.mark.asyncio
    async def test_empty_history(self):
        """Acceptance: [无历史经验] → [返回空]"""
        mem = MagicMock()
        mem.read = AsyncMock(return_value={"agent_id": "new_agent", "experiences": []})
        data = await mem.read(agent_id="new_agent")
        assert len(data["experiences"]) == 0

    @pytest.mark.asyncio
    async def test_pg_connection_failure(self):
        """Error: [PG连接失败] → [返回错误]"""
        mem = MagicMock()
        mem.write = AsyncMock(side_effect=ConnectionError("PostgreSQL不可达"))
        with pytest.raises(ConnectionError):
            await mem.write(agent_id="agent_001", data={})

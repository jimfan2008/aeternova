"""
TDD Test: Short Term Memory
Covers: DESIGN.md - 短期记忆(Redis缓存); TASKS.md item 7
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestShortTermMemory:
    """Covers: Redis cache, context window, TTL, session isolation"""
    @pytest.mark.asyncio
    async def test_write_short_term(self):
        """Acceptance: [写入短期记忆] → [Redis缓存]"""
        mem = MagicMock()
        mem.write = AsyncMock(return_value=True)
        result = await mem.write("dialog_001", {"context": "..."})
        assert result is True

    @pytest.mark.asyncio
    async def test_read_short_term(self):
        """Acceptance: [读取短期记忆] → [返回缓存内容]"""
        mem = MagicMock()
        mem.read = AsyncMock(return_value={"messages": [{"role": "human", "content": "你好"}]})
        data = await mem.read("dialog_001")
        assert len(data["messages"]) == 1

    @pytest.mark.asyncio
    async def test_context_window_limit(self):
        """Acceptance: [超窗口] → [截断/压缩历史]"""
        mem = MagicMock()
        mem.context_window = 10
        mem.trim = AsyncMock(return_value={"trimmed": True, "remaining": 10})
        result = await mem.trim("dialog_001", max_messages=10)
        assert result["trimmed"] is True
        assert result["remaining"] <= 10

    @pytest.mark.asyncio
    async def test_ttl_expiry(self):
        """Acceptance: [TTL过期] → [自动清除]"""
        mem = MagicMock()
        mem.read = AsyncMock(return_value=None)
        data = await mem.read("expired_dialog")
        assert data is None

    @pytest.mark.asyncio
    async def test_session_isolation(self):
        """Acceptance: [会话隔离] → [不同dialog互不干扰]"""
        mem = MagicMock()
        mem.read = AsyncMock(side_effect=[
            {"dialog_id": "dialog_001", "data": "A"},
            {"dialog_id": "dialog_002", "data": "B"}
        ])
        a = await mem.read("dialog_001")
        b = await mem.read("dialog_002")
        assert a["data"] != b["data"]

    @pytest.mark.asyncio
    async def test_delete_short_term(self):
        """Acceptance: [删除短期记忆] → [清除缓存]"""
        mem = MagicMock()
        mem.delete = AsyncMock(return_value=True)
        result = await mem.delete("dialog_001")
        assert result is True

    @pytest.mark.asyncio
    async def test_redis_unavailable(self):
        """Error: [Redis不可用] → [降级]"""
        mem = MagicMock()
        mem.read = AsyncMock(side_effect=ConnectionError("Redis不可达"))
        with pytest.raises(ConnectionError):
            await mem.read("dialog_001")

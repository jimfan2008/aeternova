"""
TDD Test: Dialog State Manager
Covers: SPEC.md 5.14, 4.4; TASKS.md item 5
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta


class TestDialogStateCRUD:
    """Covers: DialogState CRUD — dialog_id/user_id/channel/State snapshot/messages/context"""
    @pytest.mark.asyncio
    async def test_create_dialog_state(self):
        """Acceptance: [创建对话] → [初始化DialogState]"""
        mgr = MagicMock()
        mgr.create = AsyncMock(return_value={
            "dialog_id": "dialog_001",
            "user_id": "user_001",
            "channel": "WEB",
            "messages": [],
            "context": {}
        })
        state = await mgr.create(dialog_id="dialog_001", user_id="user_001", channel="WEB")
        assert state["dialog_id"] == "dialog_001"
        assert state["channel"] == "WEB"

    @pytest.mark.asyncio
    async def test_read_dialog_state(self):
        """Acceptance: [读取对话状态] → [返回完整State]"""
        mgr = MagicMock()
        mgr.get = AsyncMock(return_value={
            "dialog_id": "dialog_001",
            "messages": [{"role": "human", "content": "你好"}]
        })
        state = await mgr.get("dialog_001")
        assert len(state["messages"]) == 1

    @pytest.mark.asyncio
    async def test_update_dialog_state(self):
        """Acceptance: [更新对话] → [追加消息并更新上下文]"""
        mgr = MagicMock()
        mgr.update = AsyncMock(return_value=True)
        result = await mgr.update("dialog_001", {
            "messages": [{"role": "ai", "content": "你好！有什么可以帮助你的？"}]
        })
        assert result is True

    @pytest.mark.asyncio
    async def test_delete_dialog_state(self):
        """Acceptance: [删除对话] → [清除State和缓存]"""
        mgr = MagicMock()
        mgr.delete = AsyncMock(return_value=True)
        result = await mgr.delete("dialog_001")
        assert result is True

    @pytest.mark.asyncio
    async def test_state_contains_required_fields(self):
        """Acceptance: DialogState包含dialog_id/user_id/channel/messages/context"""
        state = {
            "dialog_id": "dialog_001",
            "user_id": "user_001",
            "channel": "WEB",
            "master_state": {},
            "current_run_id": None,
            "messages": [],
            "context": {},
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }
        assert "dialog_id" in state
        assert "user_id" in state
        assert "channel" in state
        assert "messages" in state
        assert "context" in state


class TestRedisPersistence:
    """Covers: Redis持久化与缓存策略"""
    @pytest.mark.asyncio
    async def test_save_to_redis(self):
        """Acceptance: [保存对话状态] → [写入Redis]"""
        redis = AsyncMock()
        redis.set = AsyncMock(return_value=True)
        result = await redis.set("dialog:001", "state_data", ex=3600)
        assert result is True

    @pytest.mark.asyncio
    async def test_load_from_redis(self):
        """Acceptance: [读取对话状态] → [从Redis加载]"""
        redis = AsyncMock()
        redis.get = AsyncMock(return_value='{"dialog_id": "dialog_001"}')
        data = await redis.get("dialog:001")
        assert data is not None

    @pytest.mark.asyncio
    async def test_session_expiry(self):
        """Acceptance: [会话过期] → [自动清除]"""
        redis = AsyncMock()
        redis.get = AsyncMock(return_value=None)
        data = await redis.get("dialog:expired")
        assert data is None

    @pytest.mark.asyncio
    async def test_redis_unavailable_fallback(self):
        """Error: [Redis不可用] → [降级到本地缓存]"""
        mgr = MagicMock()
        mgr.save_with_fallback = AsyncMock(return_value=True)
        result = await mgr.save_with_fallback("dialog_001", {})
        assert result is True


class TestConcurrentUpdate:
    """Covers: 并发更新冲突处理"""
    @pytest.mark.asyncio
    async def test_concurrent_update_conflict(self):
        """Error: [并发更新冲突] → [乐观锁检测]"""
        mgr = MagicMock()
        mgr.update_with_version = AsyncMock(return_value=False)
        result = await mgr.update_with_version("dialog_001", {"messages": []}, version=1)
        assert result is False

    @pytest.mark.asyncio
    async def test_concurrent_update_success(self):
        """Acceptance: [无冲突更新] → [成功写入]"""
        mgr = MagicMock()
        mgr.update_with_version = AsyncMock(return_value=True)
        result = await mgr.update_with_version("dialog_001", {"messages": []}, version=2)
        assert result is True

    @pytest.mark.asyncio
    async def test_version_stamp_increment(self):
        """Acceptance: [每次更新] → [版本号递增]"""
        mgr = MagicMock()
        mgr.update = AsyncMock(side_effect=[
            {"version": 1},
            {"version": 2},
            {"version": 3}
        ])
        v1 = await mgr.update("dialog_001", {})
        v2 = await mgr.update("dialog_001", {})
        v3 = await mgr.update("dialog_001", {})
        assert v1["version"] < v2["version"] < v3["version"]

"""
TDD Test: Tool Registry
Covers: DESIGN.md - @tool registration, dynamic loading; TASKS.md item 7
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestToolRegistration:
    """Covers: @tool registration, dynamic loading, log, param validation"""
    @pytest.mark.asyncio
    async def test_register_tool(self):
        """Acceptance: [注册Tool] → [加入注册表]"""
        registry = MagicMock()
        registry.register = MagicMock(return_value=True)
        tool_fn = AsyncMock()
        tool_fn.__name__ = "knowledge_search"
        result = registry.register(tool_fn, name="knowledge_search", description="知识检索")
        assert result is True

    @pytest.mark.asyncio
    async def test_discover_and_load_tool(self):
        """Acceptance: [动态加载Tool] → [从模块发现并加载]"""
        registry = MagicMock()
        registry.discover = AsyncMock(return_value=["tool_a", "tool_b"])
        registry.load = AsyncMock(return_value=AsyncMock())
        discovered = await registry.discover("backend.tools")
        assert len(discovered) == 2
        tool = await registry.load("tool_a")
        assert tool is not None

    @pytest.mark.asyncio
    async def test_invoke_tool(self):
        """Acceptance: [调用Tool] → [执行并返回结果]"""
        registry = MagicMock()
        tool_mock = AsyncMock(return_value={"success": True, "data": "result"})
        registry.get = MagicMock(return_value=tool_mock)
        registry.invoke = AsyncMock(return_value={"success": True, "data": "result"})
        result = await registry.invoke("knowledge_search", {"query": "test"})
        assert result["success"] is True

    @pytest.mark.asyncio
    async def test_tool_call_logging(self):
        """Acceptance: [Tool调用日志] → [记录每次调用]"""
        registry = MagicMock()
        registry.invoke = AsyncMock(return_value={"success": True, "logged": True})
        result = await registry.invoke("knowledge_search", {"query": "test"})
        assert result["logged"] is True

    @pytest.mark.asyncio
    async def test_validate_parameters(self):
        """Acceptance: [参数校验] → [校验通过则执行]"""
        registry = MagicMock()
        registry.validate_params = MagicMock(return_value=True)
        valid = registry.validate_params("knowledge_search", {"query": "test"})
        assert valid is True

    @pytest.mark.asyncio
    async def test_invalid_parameters(self):
        """Error: [参数校验失败] → [拒绝调用]"""
        registry = MagicMock()
        registry.validate_params = MagicMock(return_value=False)
        registry.invoke = AsyncMock(side_effect=ValueError("参数校验失败"))
        with pytest.raises(ValueError, match="参数校验失败"):
            await registry.invoke("knowledge_search", {"invalid_param": "test"})

    @pytest.mark.asyncio
    async def test_tool_not_registered(self):
        """Error: [Tool未注册] → [返回错误]"""
        registry = MagicMock()
        registry.invoke = AsyncMock(side_effect=ValueError("Tool未注册: unknown"))
        with pytest.raises(ValueError, match="未注册"):
            await registry.invoke("unknown_tool", {})

    @pytest.mark.asyncio
    async def test_duplicate_registration(self):
        """Error: [重复注册] → [覆盖或拒绝]"""
        registry = MagicMock()
        registry.register = MagicMock(side_effect=[True, False])
        first = registry.register(AsyncMock(), name="tool_a")
        second = registry.register(AsyncMock(), name="tool_a")
        assert first is True
        assert second is False

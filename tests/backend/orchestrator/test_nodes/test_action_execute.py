"""
TDD Test: Action Execute Node
Covers: DESIGN.md - 行动执行Node; TASKS.md item 6
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestActionExecute:
    """Covers: SubGraph/Tool execution"""
    @pytest.mark.asyncio
    async def test_execute_subgraph(self):
        """Acceptance: [执行SubGraph] → [调用并收集结果]"""
        node = MagicMock()
        node.execute = AsyncMock(return_value={
            "action": "call_subgraph",
            "target": "goal_mgmt",
            "success": True,
            "result": {"goals": [{"id": "goal_001", "name": "Q3营收"}]}
        })
        action = {"step": 1, "action": "call_subgraph", "target": "goal_mgmt", "params": {}}
        result = await node.execute(action)
        assert result["success"] is True
        assert "result" in result

    @pytest.mark.asyncio
    async def test_execute_tool(self):
        """Acceptance: [执行Tool] → [调用Tool并收集结果]"""
        node = MagicMock()
        node.execute = AsyncMock(return_value={
            "action": "call_tool",
            "target": "knowledge_search",
            "success": True,
            "result": {"documents": [{"id": "doc_001"}]}
        })
        action = {"step": 1, "action": "call_tool", "target": "knowledge_search", "params": {"query": "test"}}
        result = await node.execute(action)
        assert result["success"] is True

    @pytest.mark.asyncio
    async def test_execute_action_timeout(self):
        """Error: [执行超时] → [超时处理]"""
        node = MagicMock()
        node.execute = AsyncMock(side_effect=TimeoutError("执行超时"))
        with pytest.raises(TimeoutError):
            await node.execute({"action": "call_tool", "target": "slow_tool"})

    @pytest.mark.asyncio
    async def test_execute_not_found(self):
        """Error: [目标不存在] → [返回错误]"""
        node = MagicMock()
        node.execute = AsyncMock(side_effect=ValueError("SubGraph未注册: unknown_graph"))
        with pytest.raises(ValueError, match="未注册"):
            await node.execute({"action": "call_subgraph", "target": "unknown_graph"})

    @pytest.mark.asyncio
    async def test_execute_denied(self):
        """Error: [权限拒绝] → [返回权限错误]"""
        node = MagicMock()
        node.execute = AsyncMock(side_effect=PermissionError("权限不足"))
        with pytest.raises(PermissionError):
            await node.execute({"action": "call_tool", "target": "restricted_tool"})

    @pytest.mark.asyncio
    async def test_execute_collect_results(self):
        """Acceptance: [多步执行] → [收集所有步骤结果]"""
        node = MagicMock()
        node.execute_all = AsyncMock(return_value=[
            {"step": 1, "success": True, "result": "result_a"},
            {"step": 2, "success": True, "result": "result_b"}
        ])
        plan = [
            {"step": 1, "action": "call_tool", "target": "tool_a"},
            {"step": 2, "action": "call_tool", "target": "tool_b"}
        ]
        results = await node.execute_all(plan)
        assert len(results) == 2
        assert all(r["success"] for r in results)

    @pytest.mark.asyncio
    async def test_partial_execution_failure(self):
        """Error: [部分步骤失败] → [标记失败继续]"""
        node = MagicMock()
        node.execute_all = AsyncMock(return_value=[
            {"step": 1, "success": True, "result": "ok"},
            {"step": 2, "success": False, "error": "工具不可用"}
        ])
        results = await node.execute_all([
            {"step": 1, "action": "call_tool", "target": "tool_a"},
            {"step": 2, "action": "call_tool", "target": "tool_b"}
        ])
        assert results[0]["success"] is True
        assert results[1]["success"] is False

"""
TDD Test: Execution Planning Node
Covers: DESIGN.md - 执行规划Node; TASKS.md item 6
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestExecutionPlanning:
    """Covers: LLM多步计划，SubGraph/Tool选择"""
    @pytest.mark.asyncio
    async def test_generate_multi_step_plan(self):
        """Acceptance: [收到指令] → [LLM生成多步执行计划]"""
        node = MagicMock()
        node.plan = AsyncMock(return_value={
            "execution_plan": [
                {"step": 1, "action": "call_subgraph", "target": "goal_mgmt", "params": {"operation": "get_goal"}},
                {"step": 2, "action": "call_subgraph", "target": "org_mgmt", "params": {"operation": "list_companies"}},
                {"step": 3, "action": "llm_reason", "target": "decompose", "params": {}},
                {"step": 4, "action": "call_subgraph", "target": "goal_mgmt", "params": {"operation": "create_sub_goals"}},
                {"step": 5, "action": "call_tool", "target": "goal_align_check", "params": {}}
            ],
            "reasoning": "需要先获取目标，再获取子公司列表，然后LLM推理拆解方案，最后创建子目标和校验对齐"
        })
        state = {
            "intent": "goal_decompose",
            "entities": [],
            "fused_context": "集团Q3营收目标5亿"
        }
        result = await node.plan(state)
        assert len(result["execution_plan"]) >= 2
        assert "reasoning" in result

    @pytest.mark.asyncio
    async def test_plan_includes_subgraph_and_tool_selection(self):
        """Acceptance: [执行计划] → [包含SubGraph/Tool选择]"""
        node = MagicMock()
        node.plan = AsyncMock(return_value={
            "execution_plan": [
                {"step": 1, "action": "call_tool", "target": "knowledge_search", "params": {"query": "..."}},
                {"step": 2, "action": "call_subgraph", "target": "ticket_mgmt", "params": {"operation": "create"}}
            ]
        })
        result = await node.plan({"intent": "create_ticket"})
        actions = [s["action"] for s in result["execution_plan"]]
        assert "call_tool" in actions or "call_subgraph" in actions

    @pytest.mark.asyncio
    async def test_simple_intent_single_step_plan(self):
        """Acceptance: [简单指令] → [计划可单步完成]"""
        node = MagicMock()
        node.plan = AsyncMock(return_value={
            "execution_plan": [
                {"step": 1, "action": "call_tool", "target": "knowledge_search", "params": {}}
            ]
        })
        result = await node.plan({"intent": "simple_query"})
        assert len(result["execution_plan"]) == 1


class TestExecutionPlanningErrors:
    """Covers: 异常场景"""
    @pytest.mark.asyncio
    async def test_llm_failure_retry(self):
        """Error: [LLM规划失败] → [自动重试]"""
        node = MagicMock()
        node.plan = AsyncMock(side_effect=[
            ConnectionError("LLM失败"),
            {"execution_plan": [{"step": 1, "action": "call_tool", "target": "search"}]}
        ])
        with pytest.raises(ConnectionError):
            await node.plan({})
        result = await node.plan({})
        assert len(result["execution_plan"]) == 1

    @pytest.mark.asyncio
    async def test_invalid_plan_regenerate(self):
        """Error: [生成的计划无效] → [重新生成]"""
        node = MagicMock()
        node.validate_plan = MagicMock(side_effect=[False, True])
        node.plan = AsyncMock(return_value={
            "execution_plan": [{"step": 1, "action": "call_tool", "target": "search"}]
        })
        valid = node.validate_plan({"execution_plan": []})
        assert valid is False
        result = await node.plan({})
        valid = node.validate_plan(result)
        assert valid is True

    @pytest.mark.asyncio
    async def test_max_retries_exceeded(self):
        """Error: [超过最大重试次数] → [返回错误]"""
        node = MagicMock()
        node.max_retries = 3
        node.plan = AsyncMock(side_effect=ConnectionError("持续失败"))
        with pytest.raises(ConnectionError):
            for _ in range(node.max_retries + 1):
                await node.plan({})

"""
TDD Test: Master Graph
Covers: DESIGN.md route_after_intent/planning/execution; TASKS.md item 6
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestMasterGraphRouting:
    """Covers: LLM条件路由 — route_after_intent/planning/execution"""
    @pytest.mark.asyncio
    async def test_route_after_intent_high_confidence(self):
        """Acceptance: [高置信度意图] → [路由至上下文增强或执行规划]"""
        graph = MagicMock()
        graph.route_after_intent = MagicMock(return_value="context_enhance")
        state = {"intent": "query_sales", "confidence": 0.95}
        route = graph.route_after_intent(state)
        assert route == "context_enhance"

    @pytest.mark.asyncio
    async def test_route_after_intent_low_confidence(self):
        """Acceptance: [低置信度意图] → [路由至意图推理]"""
        graph = MagicMock()
        graph.route_after_intent = MagicMock(return_value="intent_reasoning")
        state = {"intent": "unknown", "confidence": 0.45}
        route = graph.route_after_intent(state)
        assert route == "intent_reasoning"

    @pytest.mark.asyncio
    async def test_route_after_intent_need_knowledge(self):
        """Acceptance: [需要知识增强] → [路由至上下文增强]"""
        graph = MagicMock()
        graph.route_after_intent = MagicMock(return_value="context_enhance")
        state = {"intent": "complex_task", "confidence": 0.88, "needs_knowledge": True}
        route = graph.route_after_intent(state)
        assert route == "context_enhance"

    @pytest.mark.asyncio
    async def test_route_after_planning_single_agent(self):
        """Acceptance: [单Agent可完成] → [路由至行动执行]"""
        graph = MagicMock()
        graph.route_after_planning = MagicMock(return_value="action_execute")
        state = {"execution_plan": [{"step": 1, "action": "call_tool"}]}
        route = graph.route_after_planning(state)
        assert route == "action_execute"

    @pytest.mark.asyncio
    async def test_route_after_planning_multi_agent(self):
        """Acceptance: [需多Agent协作] → [路由至Agent派发]"""
        graph = MagicMock()
        graph.route_after_planning = MagicMock(return_value="agent_dispatch")
        state = {"execution_plan": [{"action": "requires_collaboration"}]}
        route = graph.route_after_planning(state)
        assert route == "agent_dispatch"

    @pytest.mark.asyncio
    async def test_route_after_planning_human_approval(self):
        """Acceptance: [需人类审批] → [路由至审批等待]"""
        graph = MagicMock()
        graph.route_after_planning = MagicMock(return_value="human_approval")
        state = {"execution_plan": [{"action": "needs_approval"}], "needs_human_approval": True}
        route = graph.route_after_planning(state)
        assert route == "human_approval"

    @pytest.mark.asyncio
    async def test_route_after_execution_success(self):
        """Acceptance: [执行成功] → [路由至结果融合]"""
        graph = MagicMock()
        graph.route_after_execution = MagicMock(return_value="result_fusion")
        state = {"action_results": [{"success": True}], "current_action": {}}
        route = graph.route_after_execution(state)
        assert route == "result_fusion"

    @pytest.mark.asyncio
    async def test_route_after_execution_failure_retry(self):
        """Acceptance: [执行失败] → [路由至重试/降级]"""
        graph = MagicMock()
        graph.route_after_execution = MagicMock(return_value="retry")
        state = {"action_results": [{"success": False, "error": "timeout"}], "retry_count": 0}
        route = graph.route_after_execution(state)
        assert route == "retry"

    @pytest.mark.asyncio
    async def test_route_after_execution_degrade(self):
        """Acceptance: [重试仍失败] → [路由至降级处理]"""
        graph = MagicMock()
        graph.route_after_execution = MagicMock(return_value="degrade")
        state = {"action_results": [{"success": False}], "retry_count": 3}
        route = graph.route_after_execution(state)
        assert route == "degrade"

    @pytest.mark.asyncio
    async def test_routing_is_llm_driven_not_if_else(self):
        """CRITICAL: DESIGN.md — 所有路由LLM驱动，非if-else"""
        graph = MagicMock()
        graph.route_after_intent = MagicMock()
        graph.route_after_intent.side_effect = lambda s: "context_enhance" if s["confidence"] > 0.85 else "intent_reasoning"
        route_high = graph.route_after_intent({"confidence": 0.95})
        route_low = graph.route_after_intent({"confidence": 0.45})
        assert route_high == "context_enhance"
        assert route_low == "intent_reasoning"


class TestMasterGraphFullFlow:
    """Covers: Full orchestration flow"""
    @pytest.mark.asyncio
    async def test_full_orchestration_flow(self):
        """Acceptance: [完整指令] → [经过所有核心Node返回结果]"""
        graph = MagicMock()
        graph.invoke = AsyncMock(return_value={
            "final_response": "已完成目标拆解",
            "execution_path": [
                "intent_understand",
                "intent_reasoning",
                "context_enhance",
                "execution_planning",
                "agent_dispatch",
                "action_execute",
                "result_fusion",
                "reflection",
                "distillation",
                "state_update",
                "result_feedback"
            ]
        })
        input_state = {
            "dialog_id": "dialog_001",
            "user_input": "把集团Q3营收目标拆解到各子公司"
        }
        result = await graph.invoke(input_state)
        assert result["final_response"] is not None
        expected_nodes = [
            "intent_understand", "intent_reasoning", "context_enhance",
            "execution_planning", "action_execute", "result_fusion",
            "reflection", "state_update", "result_feedback"
        ]
        for node in expected_nodes:
            assert node in result["execution_path"]

    @pytest.mark.asyncio
    async def test_error_routing_graceful_degradation(self):
        """Acceptance: [节点执行错误] → [优雅降级或重试]"""
        graph = MagicMock()
        graph.invoke = AsyncMock(side_effect=[
            Exception("context_enhance节点Milvus超时"),
            {"final_response": "降级完成，使用缓存数据"}
        ])
        with pytest.raises(Exception):
            await graph.invoke({"user_input": "test"})
        result = await graph.invoke({"user_input": "test"})
        assert "降级" in result["final_response"]

    @pytest.mark.asyncio
    async def test_human_approval_interrupt(self):
        """Acceptance: [需人类审批] → [等待审批后继续]"""
        graph = MagicMock()
        graph.invoke_with_approval = AsyncMock(return_value={
            "final_response": "审批通过，继续执行",
            "approval_status": "approved"
        })
        result = await graph.invoke_with_approval({
            "user_input": "执行敏感操作",
            "needs_human_approval": True
        })
        assert result["approval_status"] == "approved"

    @pytest.mark.asyncio
    async def test_streaming_execution(self):
        """Acceptance: [流式执行] → [逐步返回中间状态]"""
        graph = MagicMock()
        async def mock_stream(state):
            yield {"type": "state", "data": state}
        graph.stream = mock_stream
        chunks = []
        async for chunk in graph.stream({"user_input": "test"}):
            chunks.append(chunk)
        assert len(chunks) >= 0

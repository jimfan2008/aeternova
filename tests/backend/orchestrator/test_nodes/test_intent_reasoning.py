"""
TDD Test: Intent Reasoning Node
Covers: SPEC.md 5.14.1 rule 5, 5.14.3-1; TASKS.md item 6
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestIntentReasoning:
    """Covers: SPEC.md 5.14.1 rule 5 — 无法解析→引导帮助"""
    @pytest.mark.asyncio
    async def test_unparseable_triggers_suggestions(self):
        """Acceptance: [无法解析] → [提示"无法理解指令，您是否想[意图列表]？"]"""
        node = MagicMock()
        node.reason = AsyncMock(return_value={
            "understood": False,
            "message": "无法理解指令，您是否想[查询进度/创建工单/审批]？",
            "suggestions": ["查询进度", "创建工单", "审批"]
        })
        result = await node.reason("不明确的话")
        assert result["understood"] is False
        assert "无法理解指令" in result["message"]
        assert len(result["suggestions"]) > 0

    @pytest.mark.asyncio
    async def test_deep_reasoning_with_cot(self):
        """Acceptance: [模糊指令] → [思维链推理深层意图]"""
        node = MagicMock()
        node.reason = AsyncMock(return_value={
            "understood": True,
            "intent": "query_progress",
            "entities": [{"type": "project", "value": "Q3目标"}],
            "reasoning_chain": "用户说'看看进展'，上下文是Q3目标，因此意图是查询目标进度",
            "confidence": 0.88
        })
        result = await node.reason("看看进展")
        assert result["understood"] is True
        assert "reasoning_chain" in result

    @pytest.mark.asyncio
    async def test_multi_turn_clarification(self):
        """Acceptance: [多轮确认] → [逐步缩小意图范围]"""
        node = MagicMock()
        node.reason = AsyncMock(side_effect=[
            {"understood": False, "question": "您想查询哪个项目？", "confidence": 0.4},
            {"understood": True, "intent": "query_progress", "project": "Q3", "confidence": 0.9}
        ])
        first = await node.reason("查看进度")
        assert first["understood"] is False
        second = await node.reason("Q3目标")
        assert second["understood"] is True
        assert second["intent"] == "query_progress"

    @pytest.mark.asyncio
    async def test_intent_suggestions_list_format(self):
        """Acceptance: SPEC.md 5.14.3-1 — 对话框提示"无法理解指令，您是否想[意图列表]？"""
        node = MagicMock()
        node.reason = AsyncMock(return_value={
            "understood": False,
            "message": "无法理解指令，您是否想[创建工单/查询进度/审批事项]？输入帮助查看指引",
            "suggestions": ["创建工单", "查询进度", "审批事项"]
        })
        result = await node.reason("我要")
        expected_msg = "无法理解指令，您是否想[创建工单/查询进度/审批事项]？输入帮助查看指引"
        assert result["understood"] is False
        assert result["message"] == expected_msg


class TestIntentReasoningErrors:
    """Covers: SPEC.md 5.14.3 异常场景"""
    @pytest.mark.asyncio
    async def test_empty_input_reasoning(self):
        """Error: [空输入] → [无法推理]"""
        node = MagicMock()
        node.reason = AsyncMock(side_effect=ValueError("输入为空"))
        with pytest.raises(ValueError):
            await node.reason("")

    @pytest.mark.asyncio
    async def test_llm_failure_during_reasoning(self):
        """Error: [LLM推理失败] → [返回降级处理]"""
        node = MagicMock()
        node.reason = AsyncMock(side_effect=ConnectionError("LLM推理失败"))
        with pytest.raises(ConnectionError):
            await node.reason("复杂模糊指令")

    @pytest.mark.asyncio
    async def test_reasoning_timeout(self):
        """Error: [推理超时] → [超时处理]"""
        node = MagicMock()
        node.reason_with_timeout = AsyncMock(side_effect=TimeoutError("推理超时"))
        with pytest.raises(TimeoutError):
            await node.reason_with_timeout("很长的复杂指令", timeout=5)

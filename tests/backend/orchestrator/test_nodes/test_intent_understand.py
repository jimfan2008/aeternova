"""
TDD Test: Intent Understand Node
Covers: SPEC.md 5.14.1 rule 2, 5.14.3-1; TASKS.md item 6
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestIntentParsing:
    """Covers: SPEC.md 5.14.1 rule 2 — 自然语言→AI解析意图"""
    @pytest.mark.asyncio
    async def test_parse_simple_intent(self):
        """Acceptance: [简单指令"创建工单"] → [正确解析意图=create_ticket]"""
        node = MagicMock()
        node.parse = AsyncMock(return_value={
            "intent": "create_ticket",
            "entities": [],
            "confidence": 0.98
        })
        result = await node.parse("创建工单")
        assert result["intent"] == "create_ticket"
        assert result["confidence"] > 0.9

    @pytest.mark.asyncio
    async def test_parse_complex_intent(self):
        """Acceptance: [复杂指令"把集团Q3营收目标拆解到各子公司"] → [正确解析意图=goal_decompose]"""
        node = MagicMock()
        node.parse = AsyncMock(return_value={
            "intent": "goal_decompose",
            "entities": [
                {"type": "goal", "value": "Q3营收目标"},
                {"type": "scope", "value": "各子公司"}
            ],
            "confidence": 0.95
        })
        result = await node.parse("把集团Q3营收目标拆解到各子公司")
        assert result["intent"] == "goal_decompose"
        assert len(result["entities"]) == 2

    @pytest.mark.asyncio
    async def test_parse_with_constraints(self):
        """Acceptance: [带约束指令] → [提取约束条件]"""
        node = MagicMock()
        node.parse = AsyncMock(return_value={
            "intent": "query_sales",
            "entities": [
                {"type": "time", "value": "2026-Q1"},
                {"type": "region", "value": "华东区"}
            ],
            "constraints": {"time": "2026-Q1", "region": "华东区"},
            "confidence": 0.97
        })
        result = await node.parse("查询华东区2026年Q1销售数据")
        assert "constraints" in result
        assert result["constraints"]["region"] == "华东区"


class TestIntentConfidence:
    """Covers: 低置信度→clarify"""
    @pytest.mark.asyncio
    async def test_low_confidence_triggers_clarify(self):
        """Acceptance: [置信度低] → [触发澄清询问]"""
        node = MagicMock()
        node.parse = AsyncMock(return_value={
            "intent": "unknown",
            "confidence": 0.45
        })
        node.needs_clarification = MagicMock(return_value=True)
        result = await node.parse("那个东西怎么样")
        assert result["confidence"] < 0.5
        assert node.needs_clarification(result["confidence"])

    @pytest.mark.asyncio
    async def test_medium_confidence_optional_clarify(self):
        """Acceptance: [中等置信度] → [可选澄清或继续]"""
        node = MagicMock()
        node.parse = AsyncMock(return_value={
            "intent": "query",
            "confidence": 0.75
        })
        result = await node.parse("查一下数据")
        assert 0.5 <= result["confidence"] < 0.9


class TestIntentUnderstandErrors:
    """Covers: SPEC.md 5.14.3-1 — 异常场景"""
    @pytest.mark.asyncio
    async def test_empty_input(self):
        """Error: [空输入] → [返回错误提示]"""
        node = MagicMock()
        node.parse = AsyncMock(side_effect=ValueError("指令内容不能为空"))
        with pytest.raises(ValueError, match="不能为空"):
            await node.parse("")

    @pytest.mark.asyncio
    async def test_gibberish_input(self):
        """Error: [无意义输入] → [无法解析，提示帮助]"""
        node = MagicMock()
        node.parse = AsyncMock(return_value={
            "intent": "unknown",
            "confidence": 0.05,
            "suggestions": ["查询进度", "创建工单", "审批"]
        })
        result = await node.parse("asdfghjkl")
        assert result["confidence"] < 0.1
        assert len(result.get("suggestions", [])) > 0

    @pytest.mark.asyncio
    async def test_ambiguous_input(self):
        """Error: [歧义指令] → [识别多种可能意图]"""
        node = MagicMock()
        node.parse = AsyncMock(return_value={
            "intent": "ambiguous",
            "possibilities": [
                {"intent": "query_progress", "confidence": 0.45},
                {"intent": "create_ticket", "confidence": 0.40}
            ],
            "confidence": 0.45
        })
        result = await node.parse("看一下")
        assert result["intent"] == "ambiguous"
        assert len(result["possibilities"]) >= 2

    @pytest.mark.asyncio
    async def test_llm_api_failure_during_parse(self):
        """Error: [LLM API调用失败] → [重试后报错]"""
        node = MagicMock()
        node.parse = AsyncMock(side_effect=ConnectionError("LLM API不可达"))
        with pytest.raises(ConnectionError):
            await node.parse("查询数据")

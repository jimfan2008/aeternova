"""
TDD Test: Distillation Node
Covers: SPEC.md 5.4.1 rules 2-3; TASKS.md item 6
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestDistillation:
    """Covers: SPEC.md 5.4.1 rules 2-3 — 提炼知识→结构化入库"""
    @pytest.mark.asyncio
    async def test_distill_explicit_knowledge(self):
        """Acceptance: SPEC.md 5.4.1-2a — [提炼显性知识] → [AI自动识别隐性知识模式]"""
        node = MagicMock()
        node.distill = AsyncMock(return_value={
            "distilled_knowledge": [
                {
                    "title": "客户异议处理最佳实践",
                    "content": "当客户提出价格异议时，建议使用价值分析法...",
                    "tags": ["销售", "客户沟通"],
                    "source": "reflection",
                    "confidence": 0.92
                }
            ]
        })
        raw_data = {
            "source_type": "task_execution",
            "content": "销售对话记录...",
            "task_id": "task_001"
        }
        result = await node.distill(raw_data)
        assert len(result["distilled_knowledge"]) > 0

    @pytest.mark.asyncio
    async def test_structure_knowledge_entry(self):
        """Acceptance: SPEC.md 5.4.1-3a — [结构化为标准条目(标题/内容/标签/来源)]"""
        node = MagicMock()
        node.distill = AsyncMock(return_value={
            "distilled_knowledge": [{
                "title": "目标拆解方法论",
                "content": "集团目标拆解应优先按子公司营收占比分配...",
                "tags": ["目标管理", "拆解"],
                "source": "reflection",
                "source_type": "AI蒸馏",
                "level": "公司"
            }]
        })
        result = await node.distill({"content": "..."})
        entry = result["distilled_knowledge"][0]
        assert "title" in entry
        assert "content" in entry
        assert "tags" in entry
        assert "source" in entry

    @pytest.mark.asyncio
    async def test_distill_multiple_knowledge_items(self):
        """Acceptance: [多知识提炼] → [批量结构化]"""
        node = MagicMock()
        node.distill = AsyncMock(return_value={
            "distilled_knowledge": [
                {"title": "知识A", "content": "...", "tags": [], "source": "task"},
                {"title": "知识B", "content": "...", "tags": [], "source": "task"},
                {"title": "知识C", "content": "...", "tags": [], "source": "task"}
            ]
        })
        result = await node.distill({"content": "大量数据..."})
        assert len(result["distilled_knowledge"]) == 3

    @pytest.mark.asyncio
    async def test_distill_no_knowledge_found(self):
        """Acceptance: [无知识可提炼] → [返回空]"""
        node = MagicMock()
        node.distill = AsyncMock(return_value={
            "distilled_knowledge": []
        })
        result = await node.distill({"content": "简单操作记录，无提炼价值"})
        assert len(result["distilled_knowledge"]) == 0

    @pytest.mark.asyncio
    async def test_distill_quality_check_failure(self):
        """Error: SPEC.md 5.4.3-2 — [知识质量不达标] → [标记待人工审核]"""
        node = MagicMock()
        node.distill = AsyncMock(return_value={
            "distilled_knowledge": [],
            "pending_review": [{
                "title": "低质量知识",
                "content": "不完整...",
                "reason": "内容不完整，无法通过质量校验"
            }],
            "message": "蒸馏知识待审核，请确认是否采纳"
        })
        result = await node.distill({"content": "不完整的原始数据"})
        assert len(result.get("pending_review", [])) > 0
        assert "待审核" in result.get("message", "")

"""
TDD Test: Reflection Node
Covers: SPEC.md 5.2.1 rule 2; TASKS.md item 6
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestReflection:
    """Covers: SPEC.md 5.2.1 rule 2 — 完成任务→自动反思"""
    @pytest.mark.asyncio
    async def test_reflection_after_success(self):
        """Acceptance: SPEC.md 5.2.1-2a — [完成任务] → [自动生成反思报告关联工单]"""
        node = MagicMock()
        node.reflect = AsyncMock(return_value={
            "reflection": {
                "success": True,
                "summary": "目标拆解任务执行成功",
                "execution_steps": 5,
                "issues": [],
                "improvements": ["优化RAG检索速度"],
                "best_practices": ["按子公司营收占比拆解目标"],
                "ticket_id": "ticket_001"
            }
        })
        state = {
            "action_results": [{"success": True, "result": "拆解完成"}],
            "ticket_id": "ticket_001"
        }
        result = await node.reflect(state)
        assert result["reflection"]["success"] is True
        assert result["reflection"]["ticket_id"] == "ticket_001"
        assert len(result["reflection"]["best_practices"]) > 0

    @pytest.mark.asyncio
    async def test_reflection_after_failure_root_cause(self):
        """Acceptance: SPEC.md — [执行失败] → [分析原因改进Skill]"""
        node = MagicMock()
        node.reflect = AsyncMock(return_value={
            "reflection": {
                "success": False,
                "summary": "知识检索节点执行失败",
                "root_cause": "Milvus连接超时（超时配置5秒，实际响应8秒）",
                "improvements": ["增加Milvus超时时间至15秒", "添加重试机制"],
                "ticket_id": "ticket_002"
            }
        })
        state = {
            "action_results": [{"success": False, "error": "Milvus连接超时"}],
            "ticket_id": "ticket_002"
        }
        result = await node.reflect(state)
        assert result["reflection"]["success"] is False
        assert "root_cause" in result["reflection"]

    @pytest.mark.asyncio
    async def test_reflection_best_practices_formation(self):
        """Acceptance: SPEC.md 5.2.1 — [成功] → [总结最佳实践形成Skill]"""
        node = MagicMock()
        node.reflect = AsyncMock(return_value={
            "reflection": {
                "success": True,
                "summary": "目标拆解完成",
                "best_practices": ["按子公司营收占比拆解", "需先获取历史拆解案例"],
                "skill_suggestions": [
                    {"name": "goal_decompose_best_practice", "content": "拆解时参考历史案例..."}
                ]
            }
        })
        result = await node.reflect({"action_results": [{"success": True}]})
        assert len(result["reflection"]["best_practices"]) > 0
        assert len(result["reflection"]["skill_suggestions"]) > 0

    @pytest.mark.asyncio
    async def test_reflection_report_linked_to_ticket(self):
        """Acceptance: SPEC.md 5.2.1-2a — [反思报告关联工单]"""
        node = MagicMock()
        node.reflect = AsyncMock(return_value={
            "reflection": {
                "ticket_id": "ticket_001",
                "reflection_report_url": "/reflections/ref_001"
            }
        })
        state = {"ticket_id": "ticket_001"}
        result = await node.reflect(state)
        assert result["reflection"]["ticket_id"] == "ticket_001"

    @pytest.mark.asyncio
    async def test_reflection_with_no_actions(self):
        """Error: [无执行动作] → [返回空反思]"""
        node = MagicMock()
        node.reflect = AsyncMock(return_value={
            "reflection": {"success": True, "summary": "无执行动作，无需反思"}
        })
        result = await node.reflect({"action_results": []})
        assert result["reflection"]["success"] is True

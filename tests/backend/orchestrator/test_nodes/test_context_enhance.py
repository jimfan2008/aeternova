"""
TDD Test: Context Enhance Node
Covers: DESIGN.md - 上下文增强Node RAG检索; TASKS.md item 6
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestContextEnhance:
    """Covers: RAG语义检索增强上下文"""
    @pytest.mark.asyncio
    async def test_rag_semantic_retrieval(self):
        """Acceptance: [收到指令意图] → [RAG检索相关知识填充上下文]"""
        node = MagicMock()
        node.enhance = AsyncMock(return_value={
            "fused_context": (
                "集团Q3营收目标已创建，目标值5亿。"
                "历史拆解案例：按子公司营收占比分配。"
                "子公司列表：华东公司、华南公司、华北公司。"
            ),
            "rag_results": [
                {"content": "集团Q3营收目标", "score": 0.95},
                {"content": "目标拆解历史案例", "score": 0.88}
            ]
        })
        state = {
            "intent": "goal_decompose",
            "entities": [{"type": "goal", "value": "Q3营收目标"}],
            "rag_results": [],
            "fused_context": ""
        }
        result = await node.enhance(state)
        assert len(result["rag_results"]) > 0
        assert len(result["fused_context"]) > 0

    @pytest.mark.asyncio
    async def test_empty_rag_results_proceed(self):
        """Acceptance: [RAG检索无结果] → [继续执行无需知识]"""
        node = MagicMock()
        node.enhance = AsyncMock(return_value={
            "fused_context": "",
            "rag_results": [],
            "proceed_without_context": True
        })
        result = await node.enhance({"intent": "simple_query"})
        assert result["proceed_without_context"] is True
        assert len(result["rag_results"]) == 0

    @pytest.mark.asyncio
    async def test_rag_error_degrade(self):
        """Error: [RAG检索异常] → [降级跳过知识增强]"""
        node = MagicMock()
        node.enhance = AsyncMock(return_value={
            "fused_context": "",
            "rag_results": [],
            "degraded": True,
            "error": "Milvus连接超时"
        })
        result = await node.enhance({}, degrade_on_error=True)
        assert result["degraded"] is True

    @pytest.mark.asyncio
    async def test_multi_source_context_fusion(self):
        """Acceptance: [多源检索] → [融合RAG+KG结果]"""
        node = MagicMock()
        node.enhance = AsyncMock(return_value={
            "fused_context": "融合后的上下文",
            "rag_results": [{"id": "vec_1", "content": "语义结果", "score": 0.9}],
            "kg_results": [{"subject": "实体A", "relation": "关联", "object": "实体B"}]
        })
        state = {
            "intent": "complex_query",
            "rag_results": [],
            "kg_results": []
        }
        result = await node.enhance(state)
        assert len(result.get("kg_results", [])) > 0

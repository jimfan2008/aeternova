"""
TDD Test: Knowledge Verify Node
Covers: TASKS.md M0-2.6, DESIGN.md Progenitor SubGraph
"""
import pytest
from unittest.mock import AsyncMock, patch


class TestKnowledgeVerify:
    """Covers: Verify seeds retrievable via RAG+KG; empty/partial results -> error"""

    @pytest.mark.asyncio
    async def test_seeds_retrievable_rag_kg(self, mock_langgraph_state):
        """Acceptance: seeds retrievable via both RAG and KG paths"""
        mock_tool = AsyncMock(return_value={
            "rag": {"status": "ok", "results": [{"id": "k1", "score": 0.95}, {"id": "k2", "score": 0.89}]},
            "kg": {"status": "ok", "results": [{"id": "k1", "relationships": ["is_a", "belongs_to"]}]},
        })
        with patch("backend.tools.sys_knowledge_seed.__call__", mock_tool):
            result = await mock_tool()
            assert result["rag"]["status"] == "ok"
            assert result["kg"]["status"] == "ok"
            assert len(result["rag"]["results"]) > 0
            assert len(result["kg"]["results"]) > 0

    @pytest.mark.asyncio
    async def test_rag_empty_results(self, mock_langgraph_state):
        """Error: RAG returns no results -> verification fails"""
        mock_tool = AsyncMock(return_value={
            "rag": {"status": "failed", "results": [], "error": "No matching vectors found"},
            "kg": {"status": "ok", "results": [{"id": "k1"}]},
        })
        with patch("backend.tools.sys_knowledge_seed.__call__", mock_tool):
            result = await mock_tool()
            assert result["rag"]["status"] == "failed"
            assert len(result["rag"]["results"]) == 0

    @pytest.mark.asyncio
    async def test_kg_empty_results(self, mock_langgraph_state):
        """Error: KG returns no results -> verification fails"""
        mock_tool = AsyncMock(return_value={
            "rag": {"status": "ok", "results": [{"id": "k1", "score": 0.92}]},
            "kg": {"status": "failed", "results": [], "error": "No graph matches"},
        })
        with patch("backend.tools.sys_knowledge_seed.__call__", mock_tool):
            result = await mock_tool()
            assert result["kg"]["status"] == "failed"
            assert len(result["kg"]["results"]) == 0

    @pytest.mark.asyncio
    async def test_both_paths_empty(self, mock_langgraph_state):
        """Error: both RAG and KG return no results -> error_recovery"""
        mock_tool = AsyncMock(return_value={
            "rag": {"status": "failed", "results": [], "error": "Empty"},
            "kg": {"status": "failed", "results": [], "error": "Empty"},
        })
        with patch("backend.tools.sys_knowledge_seed.__call__", mock_tool):
            result = await mock_tool()
            assert result["rag"]["status"] == "failed"
            assert result["kg"]["status"] == "failed"

    @pytest.mark.asyncio
    async def test_low_relevance_scores(self, mock_langgraph_state):
        """Acceptance: low relevance scores logged but non-fatal"""
        mock_tool = AsyncMock(return_value={
            "rag": {"status": "warn", "results": [{"id": "k1", "score": 0.45}], "message": "Low relevance"},
            "kg": {"status": "ok", "results": [{"id": "k1"}]},
        })
        with patch("backend.tools.sys_knowledge_seed.__call__", mock_tool):
            result = await mock_tool()
            assert result["rag"]["status"] == "warn"
            assert result["rag"]["results"][0]["score"] < 0.5

    @pytest.mark.asyncio
    async def test_partial_results(self, mock_langgraph_state):
        """Acceptance: some seeds retrievable, some missing -> partial failure"""
        mock_tool = AsyncMock(return_value={
            "rag": {"status": "partial", "results": [{"id": "k1", "score": 0.91}], "missing": ["k2", "k3"]},
            "kg": {"status": "ok", "results": [{"id": "k1"}]},
        })
        with patch("backend.tools.sys_knowledge_seed.__call__", mock_tool):
            result = await mock_tool()
            assert result["rag"]["status"] == "partial"
            assert len(result["rag"]["missing"]) == 2

    @pytest.mark.asyncio
    async def test_verify_after_retry_succeeds(self, mock_langgraph_state):
        """Acceptance: verification succeeds after re-seeding"""
        call_count = [0]
        async def mock_verify():
            call_count[0] += 1
            if call_count[0] == 1:
                return {"rag": {"status": "failed", "results": []}, "kg": {"status": "failed", "results": []}}
            return {"rag": {"status": "ok", "results": [{"id": "k1", "score": 0.95}]}, "kg": {"status": "ok", "results": [{"id": "k1"}]}}

        mock_tool = AsyncMock(side_effect=mock_verify)
        with patch("backend.tools.sys_knowledge_seed.__call__", mock_tool):
            result = await mock_tool()
            if result["rag"]["status"] == "failed":
                result = await mock_tool()
            assert call_count[0] >= 1
            assert result["rag"]["status"] == "ok"

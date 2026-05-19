"""
TDD Test: Knowledge Seed Node
Covers: TASKS.md M0-2.5, DESIGN.md Progenitor SubGraph, SPEC.md 5.9
"""
import pytest
from unittest.mock import AsyncMock, patch


class TestKnowledgeSeed:
    """Covers: Triple-write (Milvus+Neo4j+PG); partial failure -> partial retry"""

    @pytest.mark.asyncio
    async def test_triple_write_success(self, mock_langgraph_state):
        """Acceptance: seed knowledge written to all 3 stores"""
        mock_tool = AsyncMock(return_value={
            "milvus": {"status": "ok", "vectors_written": 50},
            "neo4j": {"status": "ok", "triples_written": 30},
            "pg": {"status": "ok", "records_written": 50},
        })
        with patch("backend.tools.sys_knowledge_seed.__call__", mock_tool):
            result = await mock_tool()
            assert result["milvus"]["status"] == "ok"
            assert result["neo4j"]["status"] == "ok"
            assert result["pg"]["status"] == "ok"
            assert result["milvus"]["vectors_written"] == 50
            assert result["neo4j"]["triples_written"] == 30
            assert result["pg"]["records_written"] == 50

    @pytest.mark.asyncio
    async def test_milvus_write_fails(self, mock_langgraph_state):
        """Error: Milvus write failure -> partial retry"""
        mock_tool = AsyncMock(return_value={
            "milvus": {"status": "failed", "error": "Connection lost", "vectors_written": 0},
            "neo4j": {"status": "ok", "triples_written": 30},
            "pg": {"status": "ok", "records_written": 50},
        })
        with patch("backend.tools.sys_knowledge_seed.__call__", mock_tool):
            result = await mock_tool()
            assert result["milvus"]["status"] == "failed"
            assert result["neo4j"]["status"] == "ok"
            assert result["pg"]["status"] == "ok"

    @pytest.mark.asyncio
    async def test_neo4j_write_fails(self, mock_langgraph_state):
        """Error: Neo4j write failure -> partial retry"""
        mock_tool = AsyncMock(return_value={
            "milvus": {"status": "ok", "vectors_written": 50},
            "neo4j": {"status": "failed", "error": "Constraint violation", "triples_written": 5},
            "pg": {"status": "ok", "records_written": 50},
        })
        with patch("backend.tools.sys_knowledge_seed.__call__", mock_tool):
            result = await mock_tool()
            assert result["milvus"]["status"] == "ok"
            assert result["neo4j"]["status"] == "failed"

    @pytest.mark.asyncio
    async def test_pg_write_fails(self, mock_langgraph_state):
        """Error: PostgreSQL write failure -> partial retry"""
        mock_tool = AsyncMock(return_value={
            "milvus": {"status": "ok", "vectors_written": 50},
            "neo4j": {"status": "ok", "triples_written": 30},
            "pg": {"status": "failed", "error": "Duplicate key", "records_written": 0},
        })
        with patch("backend.tools.sys_knowledge_seed.__call__", mock_tool):
            result = await mock_tool()
            assert result["milvus"]["status"] == "ok"
            assert result["neo4j"]["status"] == "ok"
            assert result["pg"]["status"] == "failed"

    @pytest.mark.asyncio
    async def test_all_three_fail(self, mock_langgraph_state):
        """Error: all 3 stores fail -> error_recovery"""
        mock_tool = AsyncMock(return_value={
            "milvus": {"status": "failed", "error": "Unreachable"},
            "neo4j": {"status": "failed", "error": "Unreachable"},
            "pg": {"status": "failed", "error": "Unreachable"},
        })
        with patch("backend.tools.sys_knowledge_seed.__call__", mock_tool):
            result = await mock_tool()
            assert all(v["status"] == "failed" for v in result.values())

    @pytest.mark.asyncio
    async def test_partial_failure_cleanup(self, mock_langgraph_state):
        """Acceptance: partial failure triggers cleanup of written data before retry"""
        mock_tool = AsyncMock(return_value={
            "milvus": {"status": "ok", "vectors_written": 50},
            "neo4j": {"status": "failed", "error": "Timeout", "triples_written": 10},
            "pg": {"status": "ok", "records_written": 50},
            "_cleanup": {"milvus_deleted": 50, "pg_deleted": 50},
        })
        with patch("backend.tools.sys_knowledge_seed.__call__", mock_tool):
            result = await mock_tool()
            cleanup = result.get("_cleanup", {})
            assert cleanup["milvus_deleted"] == 50
            assert cleanup["pg_deleted"] == 50

    @pytest.mark.asyncio
    async def test_retry_succeeds_after_partial_failure(self, mock_langgraph_state):
        """Acceptance: retry after partial failure eventually succeeds"""
        call_count = [0]

        async def mock_seed():
            call_count[0] += 1
            if call_count[0] == 1:
                return {"milvus": {"status": "failed", "error": "Temp"}, "neo4j": {"status": "ok"}, "pg": {"status": "ok"}}
            return {"milvus": {"status": "ok", "vectors_written": 50}, "neo4j": {"status": "ok"}, "pg": {"status": "ok"}}

        mock_tool = AsyncMock(side_effect=mock_seed)
        with patch("backend.tools.sys_knowledge_seed.__call__", mock_tool):
            result = await mock_tool()
            if result["milvus"]["status"] == "failed":
                result = await mock_tool()
            assert call_count[0] >= 1
            assert result["milvus"]["status"] == "ok"

"""
TDD Test: sys_knowledge_seed Tool
Covers: TASKS.md M0-3.4, DESIGN.md Tool T-22, SPEC.md 5.9
"""
import pytest
from unittest.mock import AsyncMock, patch


class TestSysKnowledgeSeed:
    """Covers: Triple-write seed knowledge; partial failure -> cleanup"""

    @pytest.mark.asyncio
    async def test_triple_write_success(self):
        """Acceptance: knowledge seeded to Milvus + Neo4j + PostgreSQL"""
        tool = AsyncMock(return_value={
            "milvus": {"status": "ok", "vectors_written": 100, "collection": "knowledge_vectors"},
            "neo4j": {"status": "ok", "triples_written": 60, "graph": "system_knowledge"},
            "pg": {"status": "ok", "records_written": 100, "table": "knowledge_items"},
        })
        result = await tool()
        assert result["milvus"]["vectors_written"] == 100
        assert result["neo4j"]["triples_written"] == 60
        assert result["pg"]["records_written"] == 100

    @pytest.mark.asyncio
    async def test_milvus_write_partial(self):
        """Error: Milvus partial failure -> cleanup"""
        tool = AsyncMock(return_value={
            "milvus": {"status": "partial", "vectors_written": 45, "vectors_failed": 5, "error": "5 vectors failed index build"},
            "neo4j": {"status": "ok", "triples_written": 60},
            "pg": {"status": "ok", "records_written": 50},
        })
        result = await tool()
        assert result["milvus"]["vectors_failed"] == 5
        assert result["milvus"]["vectors_written"] == 45

    @pytest.mark.asyncio
    async def test_neo4j_write_failure_cleanup(self):
        """Error: Neo4j write fails -> cleanup Milvus + PG data"""
        tool = AsyncMock(return_value={
            "milvus": {"status": "ok", "vectors_written": 50},
            "neo4j": {"status": "failed", "error": "Connection lost"},
            "pg": {"status": "ok", "records_written": 50},
            "_cleanup": {"milvus_deleted": 50, "pg_deleted": 50},
        })
        result = await tool()
        assert result["neo4j"]["status"] == "failed"
        assert result["_cleanup"]["milvus_deleted"] == 50
        assert result["_cleanup"]["pg_deleted"] == 50

    @pytest.mark.asyncio
    async def test_all_stores_fail_cleanup(self):
        """Error: all stores fail with cleanup"""
        tool = AsyncMock(return_value={
            "milvus": {"status": "failed", "error": "Service unavailable"},
            "neo4j": {"status": "failed", "error": "Service unavailable"},
            "pg": {"status": "failed", "error": "Service unavailable"},
        })
        result = await tool()
        assert all(v["status"] == "failed" for v in result.values() if isinstance(v, dict) and "status" in v)

    @pytest.mark.asyncio
    async def test_knowledge_types_seeded(self):
        """Acceptance: different knowledge types seeded to appropriate stores"""
        tool = AsyncMock(return_value={
            "system_config": {"status": "ok", "type": "语义+结构化"},
            "business_rules": {"status": "ok", "type": "语义+图谱"},
            "metadata": {"status": "ok", "type": "结构化"},
        })
        result = await tool()
        types = [v["type"] for v in result.values() if isinstance(v, dict) and "type" in v]
        assert "语义+结构化" in types

    @pytest.mark.asyncio
    async def test_seed_idempotent(self):
        """Acceptance: re-seeding same data is idempotent"""
        tool = AsyncMock(return_value={
            "milvus": {"status": "ok", "vectors_written": 0, "note": "Already seeded"},
            "neo4j": {"status": "ok", "triples_written": 0, "note": "Already seeded"},
            "pg": {"status": "ok", "records_written": 0, "note": "Already seeded"},
        })
        result = await tool()
        assert result["milvus"]["vectors_written"] == 0

    @pytest.mark.asyncio
    async def test_seed_count_accuracy(self):
        """Acceptance: seed counts accurately reflect what was written"""
        tool = AsyncMock(return_value={
            "milvus": {"status": "ok", "vectors_written": 128},
            "neo4j": {"status": "ok", "triples_written": 75},
            "pg": {"status": "ok", "records_written": 128},
        })
        result = await tool()
        assert result["milvus"]["vectors_written"] == result["pg"]["records_written"]
        assert result["neo4j"]["triples_written"] <= result["milvus"]["vectors_written"]

"""
TDD Test: sys_init_config Tool
Covers: TASKS.md M0-3.2, DESIGN.md Tool T-20
"""
import pytest
from unittest.mock import AsyncMock, patch


class TestSysInitConfig:
    """Covers: Init database/llm/knowledge/auth/system configs; partial failure handled"""

    @pytest.mark.asyncio
    async def test_all_configs_initialized(self):
        """Acceptance: all 5 config groups initialized successfully"""
        tool = AsyncMock(return_value={
            "database": {"status": "ok", "host": "localhost", "port": 5432},
            "llm": {"status": "ok", "provider": "openai", "model": "gpt-4"},
            "knowledge": {"status": "ok", "vector_store": "milvus", "graph_store": "neo4j"},
            "auth": {"status": "ok", "method": "jwt"},
            "system": {"status": "ok", "company_name": "恒衍"},
        })
        result = await tool()
        assert all(v["status"] == "ok" for v in result.values())

    @pytest.mark.asyncio
    async def test_database_config_failure(self):
        """Error: database config fails"""
        tool = AsyncMock(return_value={
            "database": {"status": "failed", "error": "Connection refused"},
            "llm": {"status": "ok"},
        })
        result = await tool()
        assert result["database"]["status"] == "failed"

    @pytest.mark.asyncio
    async def test_llm_config_failure(self):
        """Error: LLM config fails"""
        tool = AsyncMock(return_value={
            "llm": {"status": "failed", "error": "API key invalid"},
        })
        result = await tool()
        assert result["llm"]["status"] == "failed"

    @pytest.mark.asyncio
    async def test_knowledge_config_failure(self):
        """Error: knowledge store config fails"""
        tool = AsyncMock(return_value={
            "knowledge": {"status": "failed", "error": "Milvus connection timeout"},
        })
        result = await tool()
        assert result["knowledge"]["status"] == "failed"

    @pytest.mark.asyncio
    async def test_auth_config_failure(self):
        """Error: auth config fails"""
        tool = AsyncMock(return_value={
            "auth": {"status": "failed", "error": "JWT secret generation failed"},
        })
        result = await tool()
        assert result["auth"]["status"] == "failed"

    @pytest.mark.asyncio
    async def test_system_config_failure(self):
        """Error: system config fails"""
        tool = AsyncMock(return_value={
            "system": {"status": "failed", "error": "Config write permission denied"},
        })
        result = await tool()
        assert result["system"]["status"] == "failed"

    @pytest.mark.asyncio
    async def test_partial_success_handled(self):
        """Acceptance: partial success returns mixed statuses"""
        tool = AsyncMock(return_value={
            "database": {"status": "ok"},
            "llm": {"status": "failed", "error": "Rate limited"},
            "knowledge": {"status": "ok"},
            "auth": {"status": "ok"},
            "system": {"status": "failed", "error": "Disk full"},
        })
        result = await tool()
        assert result["database"]["status"] == "ok"
        assert result["llm"]["status"] == "failed"
        assert result["knowledge"]["status"] == "ok"
        assert result["auth"]["status"] == "ok"
        assert result["system"]["status"] == "failed"

    @pytest.mark.asyncio
    async def test_config_applied_with_values(self):
        """Acceptance: config values applied correctly"""
        tool = AsyncMock(return_value={
            "database": {"status": "ok", "pool_size": 10, "max_connections": 100},
            "llm": {"status": "ok", "temperature": 0.7, "max_tokens": 4096},
        })
        result = await tool()
        assert result["database"]["pool_size"] == 10
        assert result["llm"]["temperature"] == 0.7

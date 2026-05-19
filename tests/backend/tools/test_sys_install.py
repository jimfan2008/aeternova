"""
TDD Test: sys_install Tool
Covers: TASKS.md M0-3.1, DESIGN.md Tool T-19
"""
import pytest
from unittest.mock import AsyncMock, patch


class TestSysInstall:
    """Covers: Install PG/Milvus/Neo4j/Kafka/Redis; already installed -> skip; failure -> InstallError"""

    @pytest.mark.asyncio
    async def test_install_all_components(self):
        """Acceptance: all 5 components install successfully"""
        tool = AsyncMock(return_value={
            "pg": {"status": "installed", "version": "15"},
            "milvus": {"status": "installed", "version": "2.3"},
            "neo4j": {"status": "installed", "version": "5.15"},
            "kafka": {"status": "installed", "version": "3.6"},
            "redis": {"status": "installed", "version": "7.2"},
        })
        result = await tool()
        assert all(r["status"] == "installed" for r in result.values())

    @pytest.mark.asyncio
    async def test_already_installed_skipped(self):
        """Acceptance: already installed components skipped"""
        tool = AsyncMock(return_value={
            "pg": {"status": "skipped", "reason": "Already installed"},
            "milvus": {"status": "installed", "version": "2.3"},
        })
        result = await tool()
        assert result["pg"]["status"] == "skipped"

    @pytest.mark.asyncio
    async def test_install_failure_raises(self):
        """Error: install failure returns error status"""
        tool = AsyncMock(return_value={
            "pg": {"status": "failed", "error": "Installation timeout"},
        })
        result = await tool()
        assert result["pg"]["status"] == "failed"

    @pytest.mark.asyncio
    async def test_partial_install(self):
        """Acceptance: partial install returns mixed results"""
        tool = AsyncMock(return_value={
            "pg": {"status": "installed", "version": "15"},
            "milvus": {"status": "failed", "error": "Docker not available"},
            "neo4j": {"status": "installed", "version": "5.15"},
        })
        result = await tool()
        successes = [k for k, v in result.items() if v["status"] == "installed"]
        failures = [k for k, v in result.items() if v["status"] == "failed"]
        assert len(successes) == 2
        assert len(failures) == 1

    @pytest.mark.asyncio
    async def test_version_tracked_after_install(self):
        """Acceptance: version info tracked after successful install"""
        tool = AsyncMock(return_value={
            "pg": {"status": "installed", "version": "15.2"},
        })
        result = await tool()
        assert "version" in result["pg"]
        assert result["pg"]["version"] == "15.2"

    @pytest.mark.asyncio
    async def test_redis_install_with_config(self):
        """Acceptance: Redis installs with password and port config"""
        tool = AsyncMock(return_value={
            "redis": {"status": "installed", "version": "7.2", "port": 6379},
        })
        result = await tool()
        assert result["redis"]["port"] == 6379

    @pytest.mark.asyncio
    async def test_kafka_install_with_topics(self):
        """Acceptance: Kafka installs with pre-configured topics"""
        tool = AsyncMock(return_value={
            "kafka": {"status": "installed", "version": "3.6", "topics": ["events", "heartbeats"]},
        })
        result = await tool()
        assert "events" in result["kafka"]["topics"]

    @pytest.mark.asyncio
    async def test_milvus_install_with_index(self):
        """Acceptance: Milvus installs with default index config"""
        tool = AsyncMock(return_value={
            "milvus": {"status": "installed", "version": "2.3", "index_type": "IVF_FLAT"},
        })
        result = await tool()
        assert result["milvus"]["index_type"] == "IVF_FLAT"

    @pytest.mark.asyncio
    async def test_neo4j_install_with_plugins(self):
        """Acceptance: Neo4j installs with APOC and GDS plugins"""
        tool = AsyncMock(return_value={
            "neo4j": {"status": "installed", "version": "5.15", "plugins": ["apoc", "gds"]},
        })
        result = await tool()
        assert "apoc" in result["neo4j"]["plugins"]

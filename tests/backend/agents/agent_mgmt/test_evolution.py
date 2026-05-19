"""
TDD Test: Agent Evolution Records
Covers: SPEC.md 5.2.1 rule 5, TASKS.md M2-21
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from backend.agents.agent_mgmt.evolution import record_evolution, get_evolution, query_evolution_by_timeline

class TestAgentEvolution:
    """Covers: SPEC.md 5.2.1 rule 5"""

    @pytest.mark.asyncio
    async def test_evolution_track_recorded(self):
        """Acceptance SPEC.md 5.2.1.5a: [技能更新]→[自动记录进化轨迹（时间/变更内容/来源），支持历史查询】"""
        await record_evolution(agent_id="agent-001", change="新增能力: 财务报表分析", source="自主学习")
        await record_evolution(agent_id="agent-001", change="技能升级: 成本核算 v2", source="人类培训")
        result = await get_evolution(agent_id="agent-001")
        assert len(result["evolution"]) == 2
        for entry in result["evolution"]:
            assert "time" in entry
            assert "change" in entry
            assert "source" in entry

    @pytest.mark.asyncio
    async def test_evolution_timeline_query(self):
        """SPEC.md 5.2.1.5a: supports timeline-based query"""
        await record_evolution(agent_id="agent-001", change="能力新增", source="自主学习")
        result = await query_evolution_by_timeline(agent_id="agent-001", start_time="2020-01-01T00:00:00")
        assert len(result["evolution"]) >= 1

    @pytest.mark.asyncio
    async def test_evolution_empty_history(self):
        """SPEC.md 5.2.1 rule 5: new agent has empty evolution history"""
        result = await get_evolution(agent_id="nonexistent")
        assert len(result["evolution"]) == 0

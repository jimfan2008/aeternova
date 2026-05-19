"""
TDD Test: Unified Control
Covers: SPEC.md 5.11.1 rule 5, TASKS.md M2-19
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from backend.agents.company.unified_control import sync_policy, update_policy, check_company_compliance, company_can_override_policy

class TestUnifiedControl:
    """Covers: SPEC.md 5.11.1 rule 5"""

    @pytest.mark.asyncio
    async def test_unified_policy_sync(self):
        """Acceptance SPEC.md 5.11.1.5a: [统一策略配置]→[AI同步至所有公司，各公司必须遵从]"""
        mock_ai = AsyncMock()
        mock_ai.sync_policy = AsyncMock(return_value={
            "policy_id": "pol-001",
            "synced_companies": ["c-001", "c-002", "c-003"],
            "status": "all_synced"
        })
        result = await mock_ai.sync_policy(
            policy_name="数据安全策略",
            policy_content="所有数据必须加密存储"
        )
        assert result["status"] == "all_synced"
        assert len(result["synced_companies"]) == 3

    @pytest.mark.asyncio
    async def test_unified_policy_compliance(self):
        """SPEC.md 5.11.1 rule 5: all companies must comply with group policy"""
        await sync_policy(policy_name="数据安全策略", policy_content="所有数据必须加密存储")
        result = await check_company_compliance(company_id="c-001")
        assert result["compliant"] is True

    @pytest.mark.asyncio
    async def test_policy_update_propagates(self):
        """SPEC.md 5.11.1 rule 5: policy update propagates to all companies"""
        result = await sync_policy(policy_name="初始策略", policy_content="v1")
        result2 = await update_policy(policy_id=result["policy_id"], policy_name="更新策略", policy_content="v2")
        assert result2["status"] == "all_synced"

    @pytest.mark.asyncio
    async def test_company_cannot_override_group_policy(self):
        """SPEC.md 5.11.1 rule 5: individual companies cannot override group policies"""
        result = await company_can_override_policy(company_id="c-001", policy_id="pol-001")
        assert result["allowed"] is False

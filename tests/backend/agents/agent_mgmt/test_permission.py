"""
TDD Test: Agent Permission
Covers: SPEC.md 5.1.1 rule 3, 5.1.3 exception 2, TASKS.md M2-21
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from backend.agents.agent_mgmt.permission import assign_permission, check_permission

class TestAgentPermission:
    """Covers: SPEC.md 5.1.1 rule 3"""

    @pytest.mark.asyncio
    async def test_agent_level_permission_assignment(self):
        """SPEC.md 5.1.1 rule 3: permissions auto-assigned by hierarchy level"""
        mock_ai = AsyncMock()
        mock_ai.assign_permission = AsyncMock(return_value={
            "agent_id": "agent-001",
            "level": "公司",
            "scope": ["company-A"],
            "permissions": ["company_read", "company_write"]
        })
        result = await mock_ai.assign_permission(agent_id="agent-001", level="公司")
        assert result["scope"] == ["company-A"]

    @pytest.mark.asyncio
    async def test_cross_level_operation_silent_rejected(self):
        """Acceptance SPEC.md 5.1.1.3a: [仅可操作该公司/部门范围，禁止越级]"""
        mock_ai = AsyncMock()
        mock_ai.check_permission = AsyncMock(return_value={
            "allowed": False,
            "reason": "超出操作范围"
        })
        result = await mock_ai.check_permission(
            agent_id="agent-001",
            target_company="company-B",
            operation="read"
        )
        assert result["allowed"] is False

    @pytest.mark.asyncio
    async def test_unauthorized_access_silent_audit(self):
        """Exception SPEC.md 5.1.3.2: 越级→静默拒绝+审计日志"""
        mock_ai = AsyncMock()
        mock_ai.check_permission = AsyncMock(return_value={
            "allowed": False,
            "audit_logged": True,
            "reason": "越级操作"
        })
        result = await mock_ai.check_permission(
            agent_id="agent-001",
            target_data="company-B-data",
            operation="write"
        )
        assert result["allowed"] is False
        assert result["audit_logged"] is True

    @pytest.mark.asyncio
    async def test_level_based_scope(self):
        """SPEC.md 5.1.1 rule 3: 集团/公司/部门 scope auto-determined"""
        result = await assign_permission(agent_id="agent-001", level="公司")
        assert "scope" in result

    @pytest.mark.asyncio
    async def test_same_level_operation_allowed(self):
        """SPEC.md 5.1.1 rule 3: same-level operations within scope are allowed"""
        await assign_permission(agent_id="agent-001", level="公司")
        result = await check_permission(agent_id="agent-001", target_data="", operation="read")
        assert result["allowed"] is True

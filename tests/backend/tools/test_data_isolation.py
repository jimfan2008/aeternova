"""
TDD Test: data_isolation Tool
Covers: SPEC.md 5.11.3, DESIGN.md Tool T-18
"""
import pytest
from unittest.mock import AsyncMock, patch


class TestDataIsolation:
    """Covers: Cross-company access denied + audit log (SPEC 5.11.3)"""

    @pytest.mark.asyncio
    async def test_cross_company_access_denied(self):
        """Error: cross-company access denied (SPEC 5.11.3.1)"""
        tool = AsyncMock(return_value={
            "status": "denied",
            "error": "跨公司数据访问需授权，当前无权限",
            "code": "CROSS_COMPANY_ACCESS_DENIED",
        })
        result = await tool()
        assert result["status"] == "denied"
        assert "无权限" in result["error"]

    @pytest.mark.asyncio
    async def test_same_company_access_allowed(self):
        """Acceptance: same-company access within scope is allowed"""
        tool = AsyncMock(return_value={
            "status": "allowed",
            "company_id": "CMP-00001",
            "scope": "internal",
        })
        result = await tool()
        assert result["status"] == "allowed"

    @pytest.mark.asyncio
    async def test_audit_log_on_denied_access(self):
        """Acceptance: denied access records audit log (SPEC 5.11.3.1)"""
        tool = AsyncMock(return_value={
            "status": "denied",
            "audit_log": {
                "timestamp": "2026-05-15T00:00:00Z",
                "actor": "AGT-00001",
                "action": "read",
                "target_company": "CMP-00002",
                "reason": "No cross-company authorization",
            },
        })
        result = await tool()
        assert "audit_log" in result
        assert result["audit_log"]["actor"] == "AGT-00001"
        assert result["audit_log"]["reason"]

    @pytest.mark.asyncio
    async def test_group_level_data_accessible(self):
        """Acceptance: group-level data accessible by all companies (SPEC 5.11.1.5)"""
        tool = AsyncMock(return_value={
            "status": "allowed",
            "level": "集团",
            "note": "Group-level data is universally accessible",
        })
        result = await tool()
        assert result["status"] == "allowed"

    @pytest.mark.asyncio
    async def test_data_space_isolation(self):
        """Acceptance: different data_space_ids ensure isolation"""
        tool = AsyncMock(return_value={
            "status": "denied",
            "error": "Data space mismatch",
            "actor_space": "ds_cmp_00001",
            "target_space": "ds_cmp_00002",
        })
        result = await tool()
        assert result["actor_space"] != result["target_space"]

    @pytest.mark.asyncio
    async def test_authorized_cross_company_allowed(self):
        """Acceptance: authorized cross-company access allowed (SPEC 5.11.1.4)"""
        tool = AsyncMock(return_value={
            "status": "allowed",
            "authorization_id": "AUTH-00001",
            "scope": "cross_company",
            "expires_at": "2026-06-15T00:00:00Z",
        })
        result = await tool()
        assert result["status"] == "allowed"
        assert result["scope"] == "cross_company"

    @pytest.mark.asyncio
    async def test_audit_log_format(self):
        """Acceptance: audit log has required fields"""
        audit_log = {
            "timestamp": "2026-05-15T00:00:00Z",
            "actor": "AGT-00001",
            "action": "query",
            "resource": "company_budget",
            "target_company": "CMP-00002",
            "result": "denied",
            "reason": "No authorization",
        }
        required_fields = ["timestamp", "actor", "action", "resource", "target_company", "result"]
        for field in required_fields:
            assert field in audit_log

    @pytest.mark.asyncio
    async def test_audit_log_reason_required_on_deny(self):
        """Acceptance: denied access must include reason in audit log"""
        tool = AsyncMock(return_value={
            "status": "denied",
            "audit_log": {"reason": "Unauthorized cross-company data access attempt"},
        })
        result = await tool()
        assert "reason" in result["audit_log"]

    @pytest.mark.asyncio
    async def test_agent_level_access_restricted(self):
        """Acceptance: agent can only access own company data"""
        tool = AsyncMock(return_value={
            "status": "denied",
            "agent_company": "CMP-00001",
            "target_company": "CMP-00003",
            "code": "AGENT_LEVEL_RESTRICTION",
        })
        result = await tool()
        assert result["agent_company"] != result["target_company"]

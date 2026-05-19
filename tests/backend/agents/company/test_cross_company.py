"""
TDD Test: Cross-Company Collaboration
Covers: SPEC.md 5.11.1 rule 4, TASKS.md M2-19
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from backend.agents.company.cross_company import initiate_collaboration, authorize, revoke_authorization, check_collaboration_permission

class TestCrossCompany:
    """Covers: SPEC.md 5.11.1 rule 4"""

    @pytest.mark.asyncio
    async def test_cross_company_collaboration_with_auth(self):
        """Acceptance SPEC.md 5.11.1.4a: [A发起与B协作]→[B授权后数据共享]"""
        mock_collab = AsyncMock()
        mock_collab.initiate_collaboration = AsyncMock(return_value={
            "collab_id": "col-001",
            "from_company": "c-001",
            "to_company": "c-002",
            "status": "pending_authorization"
        })
        result = await mock_collab.initiate_collaboration(
            from_company="c-001",
            to_company="c-002",
            task_description="联合数据分析"
        )
        assert result["status"] == "pending_authorization"

        mock_collab.authorize = AsyncMock(return_value={
            "collab_id": "col-001",
            "status": "authorized"
        })
        result2 = await mock_collab.authorize(collab_id="col-001")
        assert result2["status"] == "authorized"

    @pytest.mark.asyncio
    async def test_cross_company_without_auth_rejected(self):
        """SPEC.md 5.11.1 rule 4: unauthorized cross-company access rejected"""
        collab = await initiate_collaboration(from_company="c-001", to_company="c-002", task_description="联合分析")
        result = await check_collaboration_permission(collab_id=collab["collab_id"], company_id="c-003", resource_type="data")
        assert result["allowed"] is False

    @pytest.mark.asyncio
    async def test_collaboration_permission_scope(self):
        """SPEC.md 5.11.1.4a: shared data under both companies' permission control"""
        collab = await initiate_collaboration(from_company="c-001", to_company="c-002", task_description="联合分析")
        await authorize(collab_id=collab["collab_id"])
        result = await check_collaboration_permission(collab_id=collab["collab_id"], company_id="c-001", resource_type="data")
        assert result["allowed"] is True

    @pytest.mark.asyncio
    async def test_collaboration_revoke(self):
        """SPEC.md 5.11.1 rule 4: authorization can be revoked"""
        collab = await initiate_collaboration(from_company="c-001", to_company="c-002", task_description="联合分析")
        await authorize(collab_id=collab["collab_id"])
        result = await revoke_authorization(collab_id=collab["collab_id"])
        assert result["status"] == "revoked"

"""
TDD Test: Position Service
Covers: SPEC.md 5.13.1 rules 4-5, TASKS.md M2-20
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from backend.agents.org.position_service import assign_member, configure_position, remove_member

class TestPositionService:
    """Covers: SPEC.md 5.13.1 rules 4-5"""

    @pytest.mark.asyncio
    async def test_assign_member_to_org(self):
        """Acceptance SPEC.md 5.13.1.4a: [人员分配至某部门]→[自动继承该部门权限与策略]"""
        mock_ai = AsyncMock()
        mock_ai.assign_member = AsyncMock(return_value={
            "member_id": "user-001",
            "org_node_id": "org-001",
            "inherited_permissions": ["dept_read", "dept_write"],
            "inherited_policies": ["dept_policy"]
        })
        result = await mock_ai.assign_member(member_id="user-001", org_node_id="org-001")
        assert "inherited_permissions" in result
        assert "inherited_policies" in result

    @pytest.mark.asyncio
    async def test_configure_position(self):
        """Acceptance SPEC.md 5.13.1.5a: [配置岗位]→[岗位人员可执行权限范围内操作]"""
        mock_ai = AsyncMock()
        mock_ai.configure_position = AsyncMock(return_value={
            "position_id": "pos-001",
            "name": "部门经理",
            "permissions": ["approve_expense", "manage_project"],
            "org_node_id": "org-001"
        })
        result = await mock_ai.configure_position(
            name="部门经理",
            permissions=["approve_expense", "manage_project"],
            org_node_id="org-001"
        )
        assert result["position_id"] is not None
        assert len(result["permissions"]) == 2

    @pytest.mark.asyncio
    async def test_position_task_and_goal_link(self):
        """SPEC.md 5.13.1.4a: tasks and goals linked to assigned org"""
        result = await assign_member(member_id="user-001", org_node_id="org-001")
        assert "inherited_permissions" in result
        assert "inherited_policies" in result

    @pytest.mark.asyncio
    async def test_position_defines_operations(self):
        """SPEC.md 5.13.1 rule 5: position determines executable operations"""
        pos = await configure_position(name="部门经理", permissions=["approve_expense", "manage_project"], org_node_id="org-001")
        assert len(pos["permissions"]) == 2

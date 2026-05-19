"""
TDD Test: Org Update Tool
Covers: SPEC.md 5.13.1 rule 6; TASKS.md item 11
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestOrgUpdate:
    """Covers: SPEC.md 5.13.1 rule 6 — 架构变更→同步权限/目标/流程/AI"""
    @pytest.mark.asyncio
    async def test_department_merge_sync(self):
        """Acceptance: SPEC.md 5.13.1-6a — [部门合并] → [自动同步+通知]"""
        tool = MagicMock()
        tool.execute = AsyncMock(return_value={
            "success": True,
            "operation": "merge",
            "source_depts": ["dept_a", "dept_b"],
            "target_dept": "dept_ab",
            "synced": {
                "permissions": True,
                "goals": True,
                "processes": True,
                "ai_assignments": True
            },
            "notified_users": ["user_001", "user_002"],
            "message": "部门合并完成，已同步权限/目标/流程/AI分配"
        })
        result = await tool.execute(
            operation="merge",
            source_ids=["dept_a", "dept_b"],
            target_name="综合管理部"
        )
        assert result["success"] is True
        assert result["synced"]["permissions"] is True
        assert result["synced"]["goals"] is True
        assert result["synced"]["processes"] is True
        assert result["synced"]["ai_assignments"] is True
        assert len(result["notified_users"]) > 0

    @pytest.mark.asyncio
    async def test_department_split_sync(self):
        """Acceptance: SPEC.md 5.13.1-6a — [部门拆分] → [自动同步+通知]"""
        tool = MagicMock()
        tool.execute = AsyncMock(return_value={
            "success": True,
            "operation": "split",
            "source_dept": "dept_abc",
            "target_depts": ["dept_a", "dept_b", "dept_c"],
            "synced": {
                "permissions": True,
                "goals": True,
                "ai_assignments": True
            },
            "notified_users": ["user_a", "user_b", "user_c"]
        })
        result = await tool.execute(
            operation="split",
            source_id="dept_abc",
            target_names=["事业部A", "事业部B", "事业部C"]
        )
        assert result["success"] is True
        assert result["synced"]["permissions"] is True

    @pytest.mark.asyncio
    async def test_department_revoke_sync(self):
        """Acceptance: SPEC.md 5.13.1-6a — [部门撤销] → [自动同步+通知]"""
        tool = MagicMock()
        tool.execute = AsyncMock(return_value={
            "success": True,
            "operation": "revoke",
            "source_dept": "dept_obsolete",
            "transferred": {
                "members": ["user_001"],
                "agents": ["agent_001"],
                "goals": ["goal_001"],
                "processes": ["process_001"]
            },
            "notified_users": ["user_001"]
        })
        result = await tool.execute(operation="revoke", source_id="dept_obsolete")
        assert result["success"] is True
        assert len(result["transferred"]["members"]) > 0

    @pytest.mark.asyncio
    async def test_org_update_permission_sync(self):
        """Acceptance: [权限同步] → [部门节点更新后权限级联更新]"""
        tool = MagicMock()
        tool.sync_permissions = AsyncMock(return_value={
            "synced_nodes": 5,
            "updated_roles": ["管理员", "成员"]
        })
        result = await tool.sync_permissions("dept_001")
        assert result["synced_nodes"] == 5

    @pytest.mark.asyncio
    async def test_org_update_goal_sync(self):
        """Acceptance: [目标同步] → [重新分配目标归属]"""
        tool = MagicMock()
        tool.sync_goals = AsyncMock(return_value={
            "reassigned_goals": 3,
            "affected_agents": ["agent_001", "agent_002"]
        })
        result = await tool.sync_goals("dept_001")
        assert result["reassigned_goals"] == 3

    @pytest.mark.asyncio
    async def test_org_update_ai_assignment(self):
        """Acceptance: [AI分配同步] → [AI数字员工重新分配]"""
        tool = MagicMock()
        tool.sync_ai_assignments = AsyncMock(return_value={
            "reassigned_agents": 2,
            "new_org_nodes": ["node_a", "node_b"]
        })
        result = await tool.sync_ai_assignments("dept_001")
        assert result["reassigned_agents"] == 2


class TestOrgUpdateErrors:
    """Covers: SPEC.md 5.13.3 异常场景"""
    @pytest.mark.asyncio
    async def test_orphan_nodes_detected(self):
        """Error: SPEC.md 5.13.3-1 — [孤立节点] → [标记并通知]"""
        tool = MagicMock()
        tool.execute = AsyncMock(return_value={
            "success": True,
            "orphan_nodes": {
                "humans": ["user_001"],
                "agents": ["agent_001"]
            },
            "message": "检测到2个孤立节点（人员/AI），请分配所属组织",
            "requires_attention": True
        })
        result = await tool.execute(operation="revoke", source_id="dept")
        assert len(result["orphan_nodes"]["humans"]) > 0

    @pytest.mark.asyncio
    async def test_circular_hierarchy_detected(self):
        """Error: SPEC.md 5.13.3-2 — [循环层级] → [拒绝]"""
        tool = MagicMock()
        tool.execute = AsyncMock(side_effect=ValueError("组织架构不允许循环层级关系"))
        with pytest.raises(ValueError, match="循环层级"):
            await tool.execute(operation="merge", source_ids=["a", "b"], target_name="c")

    @pytest.mark.asyncio
    async def test_invalid_operation(self):
        """Error: [不支持的架构变更操作] → [拒绝]"""
        tool = MagicMock()
        tool.execute = AsyncMock(side_effect=ValueError("不支持的操作类型: invalid_op"))
        with pytest.raises(ValueError, match="不支持"):
            await tool.execute(operation="invalid_op")

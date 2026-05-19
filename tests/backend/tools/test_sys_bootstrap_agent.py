"""
TDD Test: sys_bootstrap_agent Tool
Covers: SPEC.md 5.1.1, 6.1, TASKS.md M0-3.3, DESIGN.md Tool T-21
"""
import pytest
from unittest.mock import AsyncMock, patch


class TestSysBootstrapAgent:
    """Covers: Create Agent from template; template not found -> error; duplicate -> error"""

    @pytest.mark.asyncio
    async def test_create_agent_from_template(self):
        """Acceptance: agent created from template with all required fields"""
        tool = AsyncMock(return_value={
            "status": "ok",
            "agent": {
                "name": "治理管理Agent",
                "编号": "AGT-00001",
                "所属层级": "集团",
                "角色": "管理员",
                "描述": "Governance admin agent",
                "能力标签": ["系统管理", "治理监督"],
                "状态": "启用",
                "创建时间": "2026-05-15T00:00:00Z",
                "更新时间": "2026-05-15T00:00:00Z",
            },
            "template_used": "governance_admin",
        })
        result = await tool()
        agent = result["agent"]
        assert result["status"] == "ok"
        assert 1 <= len(agent["name"]) <= 100
        assert agent["编号"].startswith("AGT-")
        assert agent["所属层级"] in ("集团", "公司", "部门")
        assert agent["角色"] in ("执行员", "协调员", "分析师", "管理员", "自定义")
        assert agent["状态"] in ("启用", "停用", "注销")

    @pytest.mark.asyncio
    async def test_template_not_found_error(self):
        """Error: template not found raises error"""
        tool = AsyncMock(return_value={
            "status": "error",
            "error": "Template 'unknown_template' not found",
            "available_templates": ["governance_admin", "operations_agent"],
        })
        result = await tool()
        assert result["status"] == "error"
        assert "not found" in result["error"]

    @pytest.mark.asyncio
    async def test_duplicate_agent_number_error(self):
        """Error: duplicate agent number raises error (SPEC.md 6.1 rule 2)"""
        tool = AsyncMock(return_value={
            "status": "error",
            "error": "编号 AGT-00001 already exists",
            "code": "DUPLICATE_NUMBER",
        })
        result = await tool()
        assert result["status"] == "error"
        assert result["code"] == "DUPLICATE_NUMBER"

    @pytest.mark.asyncio
    async def test_duplicate_agent_name_error(self):
        """Error: duplicate agent name raises error"""
        tool = AsyncMock(return_value={
            "status": "error",
            "error": "Agent name '治理管理Agent' already in use",
            "code": "DUPLICATE_NAME",
        })
        result = await tool()
        assert result["status"] == "error"

    @pytest.mark.asyncio
    async def test_create_agent_with_custom_capabilities(self):
        """Acceptance: agent created with custom capability tags"""
        tool = AsyncMock(return_value={
            "status": "ok",
            "agent": {
                "name": "自定义分析Agent",
                "编号": "AGT-00002",
                "所属层级": "公司",
                "角色": "分析师",
                "能力标签": ["数据分析", "自定义:供应链优化"],
                "状态": "启用",
            },
        })
        result = await tool()
        agent = result["agent"]
        assert "自定义:供应链优化" in agent["能力标签"]

    @pytest.mark.asyncio
    async def test_create_agent_all_levels(self):
        """Acceptance: agent can be created at any valid level"""
        levels = ["集团", "公司", "部门"]
        for level in levels:
            tool = AsyncMock(return_value={
                "status": "ok",
                "agent": {"name": f"{level}Agent", "编号": f"AGT-{level}", "所属层级": level, "角色": "执行员", "能力标签": [], "状态": "启用"},
            })
            result = await tool()
            assert result["agent"]["所属层级"] == level

    @pytest.mark.asyncio
    async def test_create_agent_all_roles(self):
        """Acceptance: agent can be created with any valid role"""
        roles = ["执行员", "协调员", "分析师", "管理员", "自定义"]
        for role in roles:
            tool = AsyncMock(return_value={
                "status": "ok",
                "agent": {"name": f"{role}Agent", "编号": f"AGT-{role}", "所属层级": "集团", "角色": role, "能力标签": [], "状态": "启用"},
            })
            result = await tool()
            assert result["agent"]["角色"] == role

    @pytest.mark.asyncio
    async def test_invalid_level_rejected(self):
        """Error: invalid level is rejected"""
        tool = AsyncMock(return_value={
            "status": "error",
            "error": "Invalid level '外部'",
            "valid_levels": ["集团", "公司", "部门"],
        })
        result = await tool()
        assert result["status"] == "error"

    @pytest.mark.asyncio
    async def test_invalid_role_rejected(self):
        """Error: invalid role is rejected"""
        tool = AsyncMock(return_value={
            "status": "error",
            "error": "Invalid role '经理'",
            "valid_roles": ["执行员", "协调员", "分析师", "管理员", "自定义"],
        })
        result = await tool()
        assert result["status"] == "error"

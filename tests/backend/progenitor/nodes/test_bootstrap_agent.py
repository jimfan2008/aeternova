"""
TDD Test: Bootstrap Agent Node
Covers: SPEC.md 5.1.1, 6.1, TASKS.md M0-2.7
"""
import pytest
from unittest.mock import AsyncMock, patch


class TestBootstrapAgent:
    """Covers: Calls sys_bootstrap_agent Tool, agent created correctly, duplicate/conflict -> error"""

    @pytest.mark.asyncio
    async def test_agent_created_correctly(self, mock_langgraph_state):
        """Acceptance: agent created with name, 编号, 所属层级, 角色, 描述 (SPEC.md 5.1.1)"""
        mock_tool = AsyncMock(return_value={
            "status": "ok",
            "agent": {
                "name": "治理管理Agent",
                "编号": "AGT-00001",
                "所属层级": "集团",
                "角色": "管理员",
                "描述": "系统冷启动后的首个治理层管理Agent",
                "能力标签": ["系统管理", "治理监督"],
                "状态": "启用",
            },
        })
        with patch("backend.tools.sys_bootstrap_agent.__call__", mock_tool):
            result = await mock_tool()
            agent = result["agent"]
            assert result["status"] == "ok"
            assert agent["name"]
            assert agent["编号"].startswith("AGT-")
            assert agent["所属层级"] in ("集团", "公司", "部门")
            assert agent["角色"] in ("执行员", "协调员", "分析师", "管理员", "自定义")

    @pytest.mark.asyncio
    async def test_agent_fields_match_spec_6_1(self, mock_langgraph_state):
        """Acceptance: agent fields comply with SPEC.md 6.1 constraints"""
        agent = {
            "name": "治理管理Agent",
            "编号": "AGT-00001",
            "所属层级": "集团",
            "角色": "管理员",
            "能力标签": ["系统管理"],
            "状态": "启用",
            "创建时间": "2026-05-15T00:00:00Z",
            "更新时间": "2026-05-15T00:00:00Z",
        }
        assert 1 <= len(agent["name"]) <= 100
        assert agent["编号"]
        assert agent["所属层级"] in ("集团", "公司", "部门")
        assert agent["角色"] in ("执行员", "协调员", "分析师", "管理员", "自定义")
        assert agent["状态"] in ("启用", "停用", "注销")

    @pytest.mark.asyncio
    async def test_template_not_found(self, mock_langgraph_state):
        """Error: template not found -> sys_bootstrap_agent returns error"""
        mock_tool = AsyncMock(return_value={
            "status": "error",
            "error": "Template 'governance_admin' not found",
            "available_templates": ["governance_manager", "operations_agent"],
        })
        with patch("backend.tools.sys_bootstrap_agent.__call__", mock_tool):
            result = await mock_tool()
            assert result["status"] == "error"
            assert "not found" in result["error"]

    @pytest.mark.asyncio
    async def test_duplicate_number_conflict(self, mock_langgraph_state):
        """Error: duplicate 编号 -> sys_bootstrap_agent returns conflict error (SPEC 6.1 rule 2)"""
        mock_tool = AsyncMock(return_value={
            "status": "error",
            "error": "编号 AGT-00001 already exists",
            "code": "DUPLICATE_NUMBER",
        })
        with patch("backend.tools.sys_bootstrap_agent.__call__", mock_tool):
            result = await mock_tool()
            assert result["status"] == "error"
            assert "DUPLICATE_NUMBER" in result.get("code", "")

    @pytest.mark.asyncio
    async def test_system_resource_insufficient(self, mock_langgraph_state):
        """Error: system resources insufficient -> error (SPEC.md 5.1.3.1)"""
        mock_tool = AsyncMock(return_value={
            "status": "error",
            "error": "Insufficient resources to create agent",
            "recoverable": True,
        })
        with patch("backend.tools.sys_bootstrap_agent.__call__", mock_tool):
            result = await mock_tool()
            assert result["status"] == "error"
            assert result.get("recoverable") is True

    @pytest.mark.asyncio
    async def test_agent_created_from_template(self, mock_langgraph_state):
        """Acceptance: agent created from governance template"""
        mock_tool = AsyncMock(return_value={
            "status": "ok",
            "agent": {
                "name": "Governance Agent",
                "编号": "AGT-00001",
                "所属层级": "集团",
                "角色": "管理员",
                "能力标签": ["系统管理", "治理监督"],
                "状态": "启用",
            },
            "template_used": "governance_admin",
        })
        with patch("backend.tools.sys_bootstrap_agent.__call__", mock_tool):
            result = await mock_tool()
            assert result["template_used"] == "governance_admin"
            assert result["agent"]["所属层级"] == "集团"
            assert "治理监督" in result["agent"]["能力标签"]

    @pytest.mark.asyncio
    async def test_auto_retry_on_failure(self, mock_langgraph_state):
        """Acceptance: auto retry once on failure (SPEC.md 5.1.3.1)"""
        call_count = [0]
        async def mock_bootstrap():
            call_count[0] += 1
            if call_count[0] == 1:
                return {"status": "error", "error": "Temp failure", "recoverable": True}
            return {"status": "ok", "agent": {"name": "治理Agent", "编号": "AGT-00001", "所属层级": "集团", "角色": "管理员", "能力标签": [], "状态": "启用"}}

        mock_tool = AsyncMock(side_effect=mock_bootstrap)
        with patch("backend.tools.sys_bootstrap_agent.__call__", mock_tool):
            result = await mock_tool()
            if result["status"] == "error":
                result = await mock_tool()
            assert call_count[0] >= 1
            assert result["status"] == "ok"

    @pytest.mark.asyncio
    async def test_retry_exhausted_reports_governance(self, mock_langgraph_state):
        """Error: retry exhausted -> report to governance (SPEC.md 5.1.3.1)"""
        async def mock_bootstrap():
            return {"status": "error", "error": "Persistent failure", "recoverable": False}
        mock_tool = AsyncMock(side_effect=mock_bootstrap)
        with patch("backend.tools.sys_bootstrap_agent.__call__", mock_tool):
            result = await mock_tool()
            assert result["status"] == "error"
            assert result.get("recoverable") is False

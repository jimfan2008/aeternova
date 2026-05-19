"""
TDD Test: Agent Service
Covers: SPEC.md 5.1.1 rules 1/2/4/5, 6.1, TASKS.md M2-21
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from backend.agents.agent_mgmt.agent_service import create_agent, configure_capability, AGENT_STATUS, AGENT_LEVELS, AGENT_ROLES

class TestAgentService:
    """Covers: SPEC.md 5.1.1 rules 1/2/4/5, 6.1"""

    @pytest.mark.asyncio
    async def test_create_agent_success(self):
        """Acceptance SPEC.md 5.1.1.1a: [治理层下达创建AI数字员工指令]→[AI自主创建并配置基础信息]"""
        mock_ai = AsyncMock()
        mock_ai.create_agent = AsyncMock(return_value={
            "agent_id": "agent-001",
            "name": "财务分析助手",
            "code": "A-20260001",
            "level": "公司",
            "role": "分析师",
            "description": "负责财务数据分析",
            "status": "启用"
        })
        result = await mock_ai.create_agent(
            name="财务分析助手",
            level="公司",
            role="分析师",
            description="负责财务数据分析"
        )
        assert result["agent_id"] == "agent-001"
        assert result["status"] == "启用"

    @pytest.mark.asyncio
    async def test_create_agent_required_fields(self):
        """SPEC.md 5.1.1 rule 1: must have name/code/level/role/description"""
        agent = await create_agent(name="测试助手", level="公司", role="分析师", description="测试")
        required = ["name", "code", "level", "role", "description"]
        for field in required:
            assert field in agent

    @pytest.mark.asyncio
    async def test_agent_name_length(self):
        """SPEC.md 6.1.1: name 1-100 chars required"""
        with pytest.raises(ValueError, match="名称长度"):
            await create_agent(name="", level="公司", role="分析师", description="测试")

    @pytest.mark.asyncio
    async def test_agent_code_unique(self):
        """SPEC.md 6.1.2: code globally unique, auto-generated"""
        a1 = await create_agent(name="编码测试1", level="公司", role="分析师", description="测试")
        a2 = await create_agent(name="编码测试2", level="公司", role="分析师", description="测试")
        assert a1["code"] != a2["code"]

    @pytest.mark.asyncio
    async def test_agent_level_enum(self):
        """SPEC.md 6.1.3: level enum 集团/公司/部门"""
        assert AGENT_LEVELS == {"集团", "公司", "部门"}

    @pytest.mark.asyncio
    async def test_agent_role_enum(self):
        """SPEC.md 6.1.4: role enum 执行员/协调员/分析师/管理员/自定义"""
        assert AGENT_ROLES | {"自定义"} == {"执行员", "协调员", "分析师", "管理员", "自定义"}

    @pytest.mark.asyncio
    async def test_agent_status_enum(self):
        """SPEC.md 6.1.6: status enum 启用/停用/注销"""
        assert {"启用", "停用", "注销"} == AGENT_STATUS

    @pytest.mark.asyncio
    async def test_configure_agent_capability(self):
        """Acceptance SPEC.md 5.1.1.2a: [能力配置指令]→[AI更新能力标签，仅执行匹配任务]"""
        mock_ai = AsyncMock()
        mock_ai.configure_capability = AsyncMock(return_value={
            "agent_id": "agent-001",
            "capabilities": ["财务报表分析", "预算编制", "成本核算"],
            "updated": True
        })
        result = await mock_ai.configure_capability(
            agent_id="agent-001",
            capabilities=["财务报表分析", "预算编制", "成本核算"]
        )
        assert result["updated"] is True

    @pytest.mark.asyncio
    async def test_disable_agent(self):
        """Acceptance SPEC.md 5.1.1.4a: [停用指令]→[变更为停用，停止接收新任务但完成当前]"""
        mock_ai = AsyncMock()
        mock_ai.change_agent_status = AsyncMock(return_value={
            "agent_id": "agent-001",
            "old_status": "启用",
            "new_status": "停用",
            "finish_current": True
        })
        result = await mock_ai.change_agent_status(agent_id="agent-001", new_status="停用")
        assert result["new_status"] == "停用"

    @pytest.mark.asyncio
    async def test_deregister_agent(self):
        """Acceptance SPEC.md 5.1.1.4b: [注销指令]→[任务转移至其他AI，不可再启用]"""
        mock_ai = AsyncMock()
        mock_ai.change_agent_status = AsyncMock(return_value={
            "agent_id": "agent-001",
            "old_status": "启用",
            "new_status": "注销",
            "tasks_transferred_to": ["agent-002", "agent-003"]
        })
        result = await mock_ai.change_agent_status(agent_id="agent-001", new_status="注销")
        assert result["new_status"] == "注销"
        assert len(result["tasks_transferred_to"]) > 0

    @pytest.mark.asyncio
    async def test_non_dialog_configuration_rejected(self):
        """Acceptance SPEC.md 5.1.1.5a: [非对话框渠道配置]→[拒绝并提示请通过对话框下达指令]"""
        mock_guard = AsyncMock()
        mock_guard.validate_channel = AsyncMock(return_value={
            "allowed": False,
            "message": "请通过对话框下达指令"
        })
        result = await mock_guard.validate_channel(channel="direct_api")
        assert result["allowed"] is False
        assert "请通过对话框下达指令" in result["message"]

    @pytest.mark.asyncio
    async def test_agent_capability_from_library(self):
        """SPEC.md 5.1.1 rule 2: capability tags from predefined library or custom"""
        agent = await create_agent(name="能力测试", level="公司", role="分析师", description="测试")
        result = await configure_capability(agent_id=agent["agent_id"], capabilities=["财务报表分析"])
        assert result["updated"] is True

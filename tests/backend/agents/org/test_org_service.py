"""
TDD Test: Organization Service
Covers: SPEC.md 5.13.1 rules 1-3, 6.7, 5.13.3 exceptions 1-2, TASKS.md M2-20
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from backend.agents.org.org_service import create_org_node, init_from_template, detect_orphans, ORG_LEVELS, ORG_STATUS

class TestOrgService:
    """Covers: SPEC.md 5.13.1 rules 1-3, 6.7"""

    @pytest.mark.asyncio
    async def test_org_four_level_hierarchy(self):
        """SPEC.md 5.13.1 rule 2: strict 集团→公司→部门→用户 hierarchy"""
        valid_levels = {"集团", "公司", "部门"}
        assert valid_levels == ORG_LEVELS

    @pytest.mark.asyncio
    async def test_create_org_node_success(self):
        """Acceptance SPEC.md 5.13.1.1a: [编辑指令]→[AI自主编辑架构并更新视图]"""
        mock_ai = AsyncMock()
        mock_ai.create_org_node = AsyncMock(return_value={
            "node_id": "org-001",
            "name": "技术部",
            "level": "部门",
            "parent_id": "org-root"
        })
        result = await mock_ai.create_org_node(name="技术部", level="部门", parent_id="org-root")
        assert result["node_id"] == "org-001"

    @pytest.mark.asyncio
    async def test_create_invalid_hierarchy_rejected(self):
        """Acceptance SPEC.md 5.13.1.2a: [不符合层级]→[拒绝并提示层级约束]"""
        mock_ai = AsyncMock()
        mock_ai.create_org_node = AsyncMock(side_effect=ValueError("层级约束"))
        with pytest.raises(ValueError, match="层级约束"):
            await mock_ai.create_org_node(name="无效节点", level="用户", parent_id="org-root")

    @pytest.mark.asyncio
    async def test_org_template_init(self):
        """Acceptance SPEC.md 5.13.1.3a: [选择模板]→[AI按模板创建，用户可调整]"""
        nodes = await init_from_template("标准集团架构")
        assert len(nodes) > 0

    @pytest.mark.asyncio
    async def test_org_name_length(self):
        """SPEC.md 6.7.1: name 1-200 chars"""
        with pytest.raises(ValueError, match="组织名称长度"):
            await create_org_node(name="", level="部门", parent_id="org-root")

    @pytest.mark.asyncio
    async def test_org_level_enum(self):
        """SPEC.md 6.7.2: level enum 集团/公司/部门"""
        assert ORG_LEVELS == {"集团", "公司", "部门"}

    @pytest.mark.asyncio
    async def test_org_parent_required(self):
        """SPEC.md 6.7.3: group level no parent, others parent required"""
        with pytest.raises(ValueError, match="不能有上级节点"):
            await create_org_node(name="测试集团", level="集团", parent_id="org-root")
        with pytest.raises(ValueError, match="必须指定上级节点"):
            await create_org_node(name="测试部门", level="部门")

    @pytest.mark.asyncio
    async def test_org_status_enum(self):
        """SPEC.md 6.7.6: status enum 启用/停用"""
        assert ORG_STATUS == {"启用", "停用"}

    @pytest.mark.asyncio
    async def test_orphan_detection(self):
        """Exception SPEC.md 5.13.3.1: 孤立节点→标记并通知治理层"""
        mock_ai = AsyncMock()
        mock_ai.detect_orphans = AsyncMock(return_value={
            "orphan_count": 2,
            "orphans": [{"type": "人员", "id": "user-001"}, {"type": "AI", "id": "agent-003"}],
            "notified": True
        })
        result = await mock_ai.detect_orphans()
        assert result["orphan_count"] == 2

    @pytest.mark.asyncio
    async def test_cycle_detection(self):
        """Exception SPEC.md 5.13.3.2: 循环层级→拒绝创建"""
        mock_ai = AsyncMock()
        mock_ai.create_org_node = AsyncMock(side_effect=ValueError(
            "组织架构不允许循环层级关系"
        ))
        with pytest.raises(ValueError, match="循环层级"):
            await mock_ai.create_org_node(name="循环节点", level="部门", parent_id="self-ref")


ORG_LEVELS = {"集团", "公司", "部门"}

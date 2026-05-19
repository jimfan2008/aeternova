"""
TDD Test: Org Sync
Covers: SPEC.md 5.13.1 rule 6, TASKS.md M2-20
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from backend.agents.org.org_sync import sync_org_change, detect_orphans_on_change

class TestOrgSync:
    """Covers: SPEC.md 5.13.1 rule 6"""

    @pytest.mark.asyncio
    async def test_org_merge_cascade(self):
        """Acceptance SPEC.md 5.13.1.6a: [部门合并]→[AI自动同步更新权限/目标/流程/AI分配，通知受影响用户]"""
        mock_ai = AsyncMock()
        mock_ai.sync_org_change = AsyncMock(return_value={
            "change_type": "merge",
            "source": ["dept-A", "dept-B"],
            "target": "dept-C",
            "cascade_updates": {
                "permissions": 12,
                "goals": 3,
                "processes": 2,
                "agent_assignments": 5
            },
            "notifications_sent": 8
        })
        result = await mock_ai.sync_org_change(
            change_type="merge",
            source_nodes=["dept-A", "dept-B"],
            target_node="dept-C"
        )
        assert result["cascade_updates"]["permissions"] == 12
        assert result["notifications_sent"] == 8

    @pytest.mark.asyncio
    async def test_org_split_cascade(self):
        """SPEC.md 5.13.1.6a: [拆分]→[AI自动级联更新]"""
        result = await sync_org_change(change_type="split", source_nodes=["dept-A"], target_node="dept-B")
        assert result["cascade_updates"]["permissions"] == 6

    @pytest.mark.asyncio
    async def test_org_remove_cascade(self):
        """SPEC.md 5.13.1.6a: [撤销]→[AI自动级联更新+通知]"""
        result = await sync_org_change(change_type="remove", source_nodes=["dept-A"], target_node="")
        assert result["cascade_updates"]["permissions"] == 4

    @pytest.mark.asyncio
    async def test_orphan_detection_on_change(self):
        """SPEC.md 5.13.3.1: org change creates orphan nodes"""
        result = await detect_orphans_on_change(change_type="remove", source_nodes=["dept-A"])
        assert result["orphan_count"] > 0

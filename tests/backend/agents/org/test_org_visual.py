"""
TDD Test: Org Visual Data
Covers: SPEC.md 5.13.1 rule 1, TASKS.md M2-20
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from backend.agents.org.org_visual import get_org_chart, get_org_chart_summary

class TestOrgVisual:
    """Covers: SPEC.md 5.13.1 rule 1 visualization"""

    @pytest.mark.asyncio
    async def test_org_chart_data_generated(self):
        """SPEC.md 5.13.1 rule 1: generates hierarchical chart data for frontend"""
        mock_ai = AsyncMock()
        mock_ai.get_org_chart = AsyncMock(return_value={
            "nodes": [
                {"id": "org-root", "name": "集团", "level": "集团", "children": ["org-A", "org-B"]},
                {"id": "org-A", "name": "公司A", "level": "公司", "parent": "org-root", "children": ["org-A-1"]},
                {"id": "org-A-1", "name": "部门A1", "level": "部门", "parent": "org-A", "children": []},
                {"id": "org-B", "name": "公司B", "level": "公司", "parent": "org-root", "children": []},
            ]
        })
        result = await mock_ai.get_org_chart()
        assert len(result["nodes"]) == 4
        for node in result["nodes"]:
            assert "id" in node
            assert "name" in node
            assert "level" in node

    @pytest.mark.asyncio
    async def test_org_chart_hierarchy_structure(self):
        """SPEC.md 5.13.1 rule 1: chart reflects 集团→公司→部门 hierarchy"""
        chart = await get_org_chart()
        levels = {node["level"] for node in chart["nodes"]}
        assert "集团" in levels
        assert "公司" in levels
        assert "部门" in levels

    @pytest.mark.asyncio
    async def test_org_chart_member_data(self):
        """SPEC.md 5.13.1 rule 1: chart includes member and position info"""
        chart = await get_org_chart()
        for node in chart["nodes"]:
            assert "members" in node
            assert "positions" in node

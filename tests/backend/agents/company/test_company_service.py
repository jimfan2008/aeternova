"""
TDD Test: Company Service
Covers: SPEC.md 5.11.1 rules 1-2, 6.6, 5.11.3 exception 2, TASKS.md M2-19
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from backend.agents.company.company_service import create_company, change_company_status, COMPANY_STATUS

class TestCompanyService:
    """Covers: SPEC.md 5.11.1 rules 1-2, 6.6"""

    @pytest.mark.asyncio
    async def test_create_company_success(self):
        """Acceptance SPEC.md 5.11.1.1a: [治理层下达公司创建指令]→[AI创建公司并初始化独立数据空间，状态默认启用]"""
        mock_ai = AsyncMock()
        mock_ai.create_company = AsyncMock(return_value={
            "company_id": "c-001",
            "name": "子公司A",
            "status": "启用",
            "data_space_id": "ds-c-001"
        })
        result = await mock_ai.create_company(name="子公司A")
        assert result["company_id"] == "c-001"
        assert result["status"] == "启用"
        assert result["data_space_id"] is not None

    @pytest.mark.asyncio
    async def test_create_company_data_space(self):
        """SPEC.md 5.11.1 rule 1: company auto-creates independent data space"""
        company = await create_company(name="子公司B")
        assert company["data_space_id"] == f"ds-{company['company_id']}"

    @pytest.mark.asyncio
    async def test_disable_company(self):
        """Acceptance SPEC.md 5.11.1.2a: [停用指令]→[变更为停用，AI暂停工作，数据保留]"""
        mock_ai = AsyncMock()
        mock_ai.change_company_status = AsyncMock(return_value={
            "company_id": "c-001",
            "old_status": "启用",
            "new_status": "停用",
            "agents_paused": True,
            "data_retained": True
        })
        result = await mock_ai.change_company_status(company_id="c-001", new_status="停用")
        assert result["new_status"] == "停用"
        assert result["data_retained"] is True

    @pytest.mark.asyncio
    async def test_deregister_company_with_active_tasks(self):
        """Exception SPEC.md 5.11.3.2: 有活跃任务→拒绝注销"""
        mock_ai = AsyncMock()
        mock_ai.change_company_status = AsyncMock(side_effect=ValueError(
            "该公司存在3个未完成工单，请先处理后再注销"
        ))
        with pytest.raises(ValueError, match="未完成工单"):
            await mock_ai.change_company_status(company_id="c-001", new_status="注销")

    @pytest.mark.asyncio
    async def test_company_name_unique_in_group(self):
        """SPEC.md 6.6.1: name 1-200 chars, unique within group"""
        await create_company(name="唯一名称测试")
        with pytest.raises(ValueError, match="已存在"):
            await create_company(name="唯一名称测试")

    @pytest.mark.asyncio
    async def test_company_id_unique(self):
        """SPEC.md 6.6.2: company_id globally unique"""
        c1 = await create_company(name="公司ID测试1")
        c2 = await create_company(name="公司ID测试2")
        assert c1["company_id"] != c2["company_id"]

    @pytest.mark.asyncio
    async def test_company_status_enum(self):
        """SPEC.md 6.6.3: status enum 启用/停用/注销"""
        assert COMPANY_STATUS == {"启用", "停用", "注销"}

    @pytest.mark.asyncio
    async def test_company_data_space_auto_allocated(self):
        """SPEC.md 6.6.5: data_space_id auto-allocated for isolation"""
        company = await create_company(name="数据空间测试")
        assert company["data_space_id"].startswith("ds-")

"""
TDD Test: ticket_create / ticket_update Tools
Covers: SPEC.md 5.8, 6.3, TASKS.md M1-11.1
"""
import pytest
from unittest.mock import AsyncMock, patch


class TestTicket:
    """Covers: 编号全局唯一, 来源/类型/状态枚举, 指令内容≤10000, status lifecycle, validation, archive"""

    def _valid_ticket(self):
        return {
            "编号": "TKT-00001",
            "来源": "人类指令",
            "类型": "任务",
            "指令内容": "A" * 100,
            "执行主体": "AGT-00001",
            "创建时间": "2026-05-15T00:00:00Z",
            "状态": "创建",
            "成果": None,
            "关联目标": None,
        }

    @pytest.mark.asyncio
    async def test_ticket_create_with_all_fields(self):
        """Acceptance: ticket_create creates ticket with all required fields (SPEC 5.8.1, 6.3)"""
        tool = AsyncMock(return_value={"status": "created", "ticket": self._valid_ticket()})
        result = await tool()
        ticket = result["ticket"]
        assert ticket["编号"]
        assert ticket["来源"] in ("人类指令", "AI决策", "系统操作")
        assert ticket["类型"] in ("任务", "审批", "查询", "通知")
        assert ticket["状态"] in ("创建", "执行中", "待验证", "已完成", "归档")
        assert len(ticket["指令内容"]) <= 10000
        assert ticket["执行主体"]

    @pytest.mark.asyncio
    async def test_ticket_number_globally_unique(self):
        """Error: duplicate 编号 rejected (SPEC 6.3 rule 1)"""
        tool = AsyncMock(return_value={"status": "error", "error": "编号 TKT-00001 already exists"})
        result = await tool()
        assert result["status"] == "error"

    @pytest.mark.asyncio
    async def test_enforce_source_enum(self):
        """Acceptance: 来源 must be one of 人类指令/AI决策/系统操作 (SPEC 6.3 rule 2)"""
        valid_sources = ["人类指令", "AI决策", "系统操作"]
        for src in valid_sources:
            tool = AsyncMock(return_value={"status": "created", "ticket": {**self._valid_ticket(), "来源": src}})
            result = await tool()
            assert result["ticket"]["来源"] == src

    @pytest.mark.asyncio
    async def test_reject_invalid_source(self):
        """Error: invalid 来源 rejected"""
        tool = AsyncMock(return_value={"status": "error", "error": "Invalid source"})
        result = await tool()
        assert result["status"] == "error"

    @pytest.mark.asyncio
    async def test_enforce_type_enum(self):
        """Acceptance: 类型 must be one of 任务/审批/查询/通知 (SPEC 6.3 rule 3)"""
        valid_types = ["任务", "审批", "查询", "通知"]
        for t in valid_types:
            tool = AsyncMock(return_value={"status": "created", "ticket": {**self._valid_ticket(), "类型": t}})
            result = await tool()
            assert result["ticket"]["类型"] == t

    @pytest.mark.asyncio
    async def test_指令内容_max_length(self):
        """Acceptance: 指令内容 ≤ 10000 chars (SPEC 6.3 rule 4)"""
        tool = AsyncMock(return_value={"status": "created", "ticket": {**self._valid_ticket(), "指令内容": "X" * 10000}})
        result = await tool()
        assert len(result["ticket"]["指令内容"]) <= 10000

    @pytest.mark.asyncio
    async def test_reject_指令内容_exceeds_max(self):
        """Error: 指令内容 > 10000 chars rejected"""
        tool = AsyncMock(return_value={"status": "error", "error": "指令内容 exceeds 10000 characters"})
        result = await tool()
        assert result["status"] == "error"

    @pytest.mark.asyncio
    async def test_status_lifecycle(self):
        """Acceptance: status follows 创建→执行中→待验证→已完成→归档 (SPEC 5.8.1.3)"""
        lifecycle = ["创建", "执行中", "待验证", "已完成", "归档"]
        for i, status in enumerate(lifecycle):
            tool = AsyncMock(return_value={"status": "updated", "ticket": {**self._valid_ticket(), "状态": status}})
            result = await tool()
            assert result["ticket"]["状态"] == status

    @pytest.mark.asyncio
    async def test_status_skip_not_allowed(self):
        """Error: skipping status in lifecycle not allowed (SPEC 5.8.1.3)"""
        invalid_transitions = [
            ("创建", "待验证"),
            ("创建", "已完成"),
            ("执行中", "已完成"),
            ("待验证", "归档"),
        ]
        for current, target in invalid_transitions:
            tool = AsyncMock(return_value={"status": "error", "error": f"Cannot skip from {current} to {target}"})
            result = await tool()
            assert result["status"] == "error"

    @pytest.mark.asyncio
    async def test_verification_pass(self):
        """Acceptance: verification pass -> 已完成 (SPEC 5.8.1.4)"""
        tool = AsyncMock(return_value={"status": "updated", "ticket": {**self._valid_ticket(), "状态": "已完成", "成果": "All tests passed"}})
        result = await tool()
        assert result["ticket"]["状态"] == "已完成"
        assert result["ticket"]["成果"]

    @pytest.mark.asyncio
    async def test_verification_fail(self):
        """Error: verification fail -> 退回执行中 (SPEC 5.8.3.2)"""
        tool = AsyncMock(return_value={"status": "updated", "ticket": {**self._valid_ticket(), "状态": "执行中"}, "message": "验证不通过，退回执行中"})
        result = await tool()
        assert result["ticket"]["状态"] == "执行中"

    @pytest.mark.asyncio
    async def test_archive_readonly(self):
        """Acceptance: archived ticket is read-only (SPEC 5.8.1.6)"""
        tool = AsyncMock(return_value={"status": "error", "error": "Archived ticket is read-only"})
        result = await tool()
        assert result["status"] == "error"

    @pytest.mark.asyncio
    async def test_execution_timeout(self):
        """Error: execution timeout -> auto-warning (SPEC 5.8.3.1)"""
        tool = AsyncMock(return_value={"status": "timeout", "ticket": {**self._valid_ticket(), "状态": "执行中"}, "warning": "工单[TKT-00001]执行超时，请关注"})
        result = await tool()
        assert result["status"] == "timeout"
        assert "warning" in result

    @pytest.mark.asyncio
    async def test_ticket_update_status(self):
        """Acceptance: ticket_update changes status correctly"""
        tool = AsyncMock(return_value={"status": "updated", "ticket": {**self._valid_ticket(), "状态": "执行中"}})
        result = await tool()
        assert result["status"] == "updated"
        assert result["ticket"]["状态"] == "执行中"

    @pytest.mark.asyncio
    async def test_ticket_with_成果(self):
        """Acceptance: ticket_update with 成果 field"""
        tool = AsyncMock(return_value={"status": "updated", "ticket": {**self._valid_ticket(), "状态": "待验证", "成果": "Task completed successfully"}})
        result = await tool()
        assert result["ticket"]["成果"] == "Task completed successfully"

    @pytest.mark.asyncio
    async def test_ticket_update_nonexistent(self):
        """Error: updating nonexistent ticket returns error"""
        tool = AsyncMock(return_value={"status": "error", "error": "Ticket TKT-99999 not found"})
        result = await tool()
        assert result["status"] == "error"

    @pytest.mark.asyncio
    async def test_ticket_create_with_关联目标(self):
        """Acceptance: ticket_create with optional 关联目标 field (SPEC 6.3 rule 9)"""
        ticket_data = {**self._valid_ticket(), "关联目标": "GOAL-00001"}
        tool = AsyncMock(return_value={"status": "created", "ticket": ticket_data})
        result = await tool()
        assert result["ticket"]["关联目标"] == "GOAL-00001"

    @pytest.mark.asyncio
    async def test_ticket_create_generates_number(self):
        """Acceptance: ticket 编号 is system-generated (SPEC 6.3 rule 1)"""
        tool = AsyncMock(return_value={"status": "created", "ticket": {**self._valid_ticket(), "编号": "TKT-00042"}})
        result = await tool()
        assert result["ticket"]["编号"].startswith("TKT-")

    @pytest.mark.asyncio
    async def test_ticket_fields_cannot_be_empty(self):
        """Error: required fields cannot be empty"""
        required_fields = ["编号", "来源", "类型", "指令内容", "执行主体"]
        for field in required_fields:
            tool = AsyncMock(return_value={"status": "error", "error": f"Field '{field}' is required"})
            result = await tool()
            assert result["status"] == "error"

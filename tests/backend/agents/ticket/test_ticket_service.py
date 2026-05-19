import pytest
from backend.agents.ticket.ticket_service import ticket_create, VALID_SOURCES, VALID_TYPES


class TestTicketService:
    @pytest.mark.asyncio
    async def test_create_ticket_from_human_instruction(self):
        ticket = await ticket_create(
            source="人类指令",
            ticket_type="任务",
            content="创建季度销售报告",
            executor_id="agent-A",
            company_id="comp-001",
        )
        assert "编号" in ticket
        assert ticket["来源"] == "人类指令"
        assert ticket["状态"] == "创建"

    @pytest.mark.asyncio
    async def test_create_ticket_from_ai_decision(self):
        ticket = await ticket_create(
            source="AI决策",
            ticket_type="任务",
            content="AI决策创建工单",
            executor_id="agent-B",
            company_id="comp-001",
        )
        assert ticket["来源"] == "AI决策"

    @pytest.mark.asyncio
    async def test_create_ticket_from_system_operation(self):
        ticket = await ticket_create(
            source="系统操作",
            ticket_type="通知",
            content="系统通知消息",
            executor_id="system",
            company_id="comp-001",
        )
        assert ticket["来源"] == "系统操作"

    @pytest.mark.asyncio
    async def test_ticket_all_required_fields(self):
        with pytest.raises(ValueError):
            await ticket_create(
                source="",
                ticket_type="",
                content="",
                executor_id="",
                company_id="",
            )

    @pytest.mark.asyncio
    async def test_ticket_field_enums(self):
        assert "人类指令" in VALID_SOURCES
        assert "AI决策" in VALID_SOURCES
        assert "系统操作" in VALID_SOURCES
        assert "任务" in VALID_TYPES
        assert "审批" in VALID_TYPES
        assert "查询" in VALID_TYPES
        assert "通知" in VALID_TYPES

    @pytest.mark.asyncio
    async def test_ticket_id_unique(self):
        t1 = await ticket_create(
            source="人类指令", ticket_type="任务", content="test1",
            executor_id="agent-A", company_id="comp-001",
        )
        t2 = await ticket_create(
            source="人类指令", ticket_type="任务", content="test2",
            executor_id="agent-A", company_id="comp-001",
        )
        assert t1["编号"] != t2["编号"]

    @pytest.mark.asyncio
    async def test_ticket_content_max_length(self):
        with pytest.raises(ValueError, match="不超过10000字符"):
            await ticket_create(
                source="人类指令", ticket_type="任务", content="x" * 10001,
                executor_id="agent-A", company_id="comp-001",
            )

    @pytest.mark.asyncio
    async def test_ticket_status_enum(self):
        ticket = await ticket_create(
            source="人类指令", ticket_type="任务", content="test",
            executor_id="agent-A", company_id="comp-001",
        )
        assert ticket["状态"] == "创建"

    @pytest.mark.asyncio
    async def test_ticket_optional_goal_link(self):
        ticket = await ticket_create(
            source="人类指令", ticket_type="任务", content="test",
            executor_id="agent-A", company_id="comp-001",
            goal_id="g-001",
        )
        assert ticket["关联目标ID"] == "g-001"

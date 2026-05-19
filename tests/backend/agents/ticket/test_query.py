import pytest
from datetime import datetime, timezone, timedelta
from backend.agents.ticket.query import query_tickets, check_timeout
from backend.agents.ticket.lifecycle import transition


class TestTicketQuery:
    @pytest.mark.asyncio
    async def test_query_multi_dimension(self):
        tickets = [
            {"编号": "T-00001", "来源": "人类指令", "类型": "任务", "状态": "已完成"},
            {"编号": "T-00002", "来源": "AI决策", "类型": "通知", "状态": "执行中"},
        ]
        result = await query_tickets(tickets, source="人类指令")
        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_query_by_source(self):
        tickets = [{"来源": "人类指令"}, {"来源": "AI决策"}]
        result = await query_tickets(tickets, source="AI决策")
        assert len(result) == 1
        assert result[0]["来源"] == "AI决策"

    @pytest.mark.asyncio
    async def test_query_by_type(self):
        tickets = [{"类型": "任务"}, {"类型": "通知"}]
        result = await query_tickets(tickets, ticket_type="任务")
        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_query_by_executor(self):
        tickets = [{"执行AI Agent ID": "agent-A"}, {"执行AI Agent ID": "agent-B"}]
        result = await query_tickets(tickets, executor_id="agent-A")
        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_query_by_status(self):
        tickets = [{"状态": "创建"}, {"状态": "已完成"}]
        result = await query_tickets(tickets, status="创建")
        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_query_by_goal(self):
        tickets = [{"关联目标ID": "g-001"}, {"关联目标ID": "g-002"}]
        result = await query_tickets(tickets, goal_id="g-001")
        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_query_by_time_range(self):
        tickets = [
            {"创建时间": "2026-01-01T10:00:00"},
            {"创建时间": "2026-06-01T10:00:00"},
        ]
        result = await query_tickets(tickets, time_range=("2026-01-01T00:00:00", "2026-03-01T00:00:00"))
        assert len(result) == 1


class TestTicketArchive:
    @pytest.mark.asyncio
    async def test_archive_completed_ticket(self):
        ticket = {"状态": "已完成"}
        result = await transition(ticket, "归档")
        assert result["状态"] == "归档"

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_archive_non_completed_rejected(self):
        pass

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_archived_readonly(self):
        pass

    @pytest.mark.skip(reason="Not implemented")
    @pytest.mark.asyncio
    async def test_archived_still_queryable(self):
        pass


class TestTicketTimeout:
    @pytest.mark.asyncio
    async def test_timeout_warning(self):
        old_time = (datetime.now(timezone.utc) - timedelta(hours=72)).isoformat()
        ticket = {"状态": "执行中", "创建时间": old_time}
        assert await check_timeout(ticket) is True

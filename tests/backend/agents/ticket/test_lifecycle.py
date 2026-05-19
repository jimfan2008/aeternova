import pytest
from backend.agents.ticket.lifecycle import transition, verify_transition_possible, TRANSITION_MAP


class TestTicketLifecycle:
    @pytest.mark.asyncio
    async def test_lifecycle_full_flow(self):
        ticket = {"状态": "创建"}
        result = await transition(ticket, "执行中")
        assert result["状态"] == "执行中"

    @pytest.mark.asyncio
    async def test_lifecycle_sequence(self):
        assert TRANSITION_MAP["创建"] == "执行中"
        assert TRANSITION_MAP["执行中"] == "待验证"
        assert TRANSITION_MAP["待验证"] == "已完成"
        assert TRANSITION_MAP["已完成"] == "归档"

    @pytest.mark.asyncio
    async def test_skip_state_rejected(self):
        ticket = {"状态": "创建"}
        with pytest.raises(ValueError, match="状态流转不允许"):
            await transition(ticket, "已完成")

    @pytest.mark.asyncio
    async def test_reverse_transition_rejected(self):
        ticket = {"状态": "已完成"}
        with pytest.raises(ValueError, match="状态流转不允许"):
            await transition(ticket, "待验证")

    @pytest.mark.asyncio
    async def test_verification_failure_returns_to_executing(self):
        ticket = {"状态": "执行中"}
        result = await transition(ticket, "待验证")
        assert result["状态"] == "待验证"

import pytest
from backend.agents.ticket.verification import verify


class TestTicketVerification:
    @pytest.mark.asyncio
    async def test_verify_pass(self):
        ticket = {"状态": "待验证"}
        result = await verify(ticket, passed=True)
        assert result["状态"] == "已完成"

    @pytest.mark.asyncio
    async def test_verify_fail(self):
        ticket = {"状态": "待验证"}
        result = await verify(ticket, passed=False)
        assert result["状态"] == "执行中"

    @pytest.mark.asyncio
    async def test_verify_fail_exception(self):
        ticket = {"状态": "待验证"}
        result = await verify(ticket, passed=False)
        assert result["状态"] == "执行中"
        assert "退回原因" in result

    @pytest.mark.asyncio
    async def test_verify_by_ai(self):
        ticket = {"状态": "待验证"}
        result = await verify(ticket, passed=True, verifier="AI")
        assert result["验证人"] == "AI"

    @pytest.mark.asyncio
    async def test_verify_by_human(self):
        ticket = {"状态": "待验证"}
        result = await verify(ticket, passed=True, verifier="human")
        assert result["验证人"] == "human"

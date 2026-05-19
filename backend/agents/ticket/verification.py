from backend.agents.ticket.lifecycle import transition


async def verify(ticket: dict, passed: bool, verifier: str = "AI") -> dict:
    if ticket.get("状态") != "待验证":
        raise ValueError("只有待验证状态的工单可以验证")

    ticket["验证人"] = verifier
    ticket["验证时间"] = __import__("datetime").datetime.now(
        __import__("datetime").timezone.utc
    ).isoformat()

    if passed:
        ticket = await transition(ticket, "已完成")
    else:
        ticket["状态"] = "执行中"
        ticket["退回原因"] = "验证不通过，退回重新执行"

    return ticket

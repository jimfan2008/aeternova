from datetime import datetime, timezone, timedelta

TIMEOUT_THRESHOLD_HOURS = 48


async def query_tickets(
    tickets: list[dict],
    time_range: tuple[str, str] = None,
    source: str = None,
    ticket_type: str = None,
    executor_id: str = None,
    status: str = None,
    goal_id: str = None,
) -> list[dict]:
    results = tickets

    if time_range:
        start, end = time_range
        results = [
            t for t in results
            if start <= t.get("创建时间", "") <= end
        ]

    if source:
        results = [t for t in results if t.get("来源") == source]
    if ticket_type:
        results = [t for t in results if t.get("类型") == ticket_type]
    if executor_id:
        results = [t for t in results if t.get("执行AI Agent ID") == executor_id]
    if status:
        results = [t for t in results if t.get("状态") == status]
    if goal_id:
        results = [t for t in results if t.get("关联目标ID") == goal_id]

    return results


async def check_timeout(ticket: dict) -> bool:
    status = ticket.get("状态", "")
    if status in ("已完成", "归档"):
        return False

    created = ticket.get("创建时间", "")
    try:
        created_time = datetime.fromisoformat(created)
        elapsed = datetime.now(timezone.utc) - created_time
        return elapsed > timedelta(hours=TIMEOUT_THRESHOLD_HOURS)
    except (ValueError, TypeError):
        return False


async def detect_timeouts(tickets: list[dict]) -> list[dict]:
    timeout_tickets = []
    for ticket in tickets:
        if await check_timeout(ticket):
            timeout_tickets.append(ticket)
    return timeout_tickets

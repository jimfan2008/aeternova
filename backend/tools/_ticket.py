from datetime import datetime, timezone

VALID_SOURCES = ["人类指令", "AI决策", "系统操作"]
VALID_TYPES = ["任务", "审批", "查询", "通知"]
VALID_STATUSES = ["创建", "执行中", "待验证", "已完成", "归档"]

VALID_TRANSITIONS = {
    "创建": {"执行中"},
    "执行中": {"待验证"},
    "待验证": {"已完成", "执行中"},
    "已完成": {"归档"},
    "归档": set(),
}

_ticket_store: dict[str, dict] = {}
_ticket_counter = 0


async def ticket_create(
    来源: str,
    类型: str,
    指令内容: str,
    执行主体: str,
    关联目标: str | None = None,
) -> dict:
    global _ticket_counter

    errors = _validate_ticket(来源, 类型, 指令内容, 执行主体)
    if errors:
        return errors

    _ticket_counter += 1
    ticket_number = f"TKT-{_ticket_counter:05d}"

    if ticket_number in _ticket_store:
        return {"status": "error", "error": f"编号 {ticket_number} already exists"}

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    ticket = {
        "编号": ticket_number,
        "来源": 来源,
        "类型": 类型,
        "指令内容": 指令内容,
        "执行主体": 执行主体,
        "创建时间": now,
        "状态": "创建",
        "成果": None,
        "关联目标": 关联目标,
    }

    _ticket_store[ticket_number] = dict(ticket)
    return {"status": "created", "ticket": ticket}


async def ticket_update(
    编号: str,
    状态: str | None = None,
    成果: str | None = None,
) -> dict:
    ticket = _ticket_store.get(编号)
    if not ticket:
        return {"status": "error", "error": f"Ticket {编号} not found"}

    if ticket["状态"] == "归档":
        return {"status": "error", "error": "Archived ticket is read-only"}

    if 状态:
        current = ticket["状态"]
        if 状态 not in VALID_STATUSES:
            return {"status": "error", "error": f"Invalid status: {状态}"}

        if 状态 not in VALID_TRANSITIONS.get(current, set()):
            return {"status": "error", "error": f"Cannot skip from {current} to {状态}"}

        ticket["状态"] = 状态

    if 成果 is not None:
        ticket["成果"] = 成果

    _ticket_store[编号] = dict(ticket)
    return {"status": "updated", "ticket": dict(ticket)}


def _validate_ticket(来源: str, 类型: str, 指令内容: str, 执行主体: str) -> dict | None:
    if not 来源:
        return {"status": "error", "error": "Field '来源' is required"}
    if not 类型:
        return {"status": "error", "error": "Field '类型' is required"}
    if not 指令内容:
        return {"status": "error", "error": "Field '指令内容' is required"}
    if not 执行主体:
        return {"status": "error", "error": "Field '执行主体' is required"}

    if 来源 not in VALID_SOURCES:
        return {"status": "error", "error": "Invalid source"}
    if 类型 not in VALID_TYPES:
        return {"status": "error", "error": f"Invalid type: {类型}"}
    if len(指令内容) > 10000:
        return {"status": "error", "error": "指令内容 exceeds 10000 characters"}

    return None

import uuid
from datetime import datetime, timezone

VALID_SOURCES = ["人类指令", "AI决策", "系统操作"]
VALID_TYPES = ["任务", "审批", "查询", "通知"]


async def ticket_create(
    source: str,
    ticket_type: str,
    content: str,
    executor_id: str,
    company_id: str,
    goal_id: str = "",
    process_id: str = "",
) -> dict:
    if source not in VALID_SOURCES:
        raise ValueError(f"无效来源: {source}，必须为 {VALID_SOURCES}")
    if ticket_type not in VALID_TYPES:
        raise ValueError(f"无效类型: {ticket_type}，必须为 {VALID_TYPES}")
    if not content or len(content) > 10000:
        raise ValueError("指令内容必填且不超过10000字符")
    if not executor_id:
        raise ValueError("执行AI Agent ID必填")
    if not company_id:
        raise ValueError("所属公司ID必填")

    ticket = {
        "编号": f"TK-{uuid.uuid4().hex[:8].upper()}",
        "来源": source,
        "类型": ticket_type,
        "指令内容": content,
        "执行AI Agent ID": executor_id,
        "执行成果": "",
        "关联目标ID": goal_id,
        "关联流程ID": process_id,
        "所属公司ID": company_id,
        "状态": "创建",
        "创建时间": datetime.now(timezone.utc).isoformat(),
        "更新时间": datetime.now(timezone.utc).isoformat(),
    }
    return ticket


async def ticket_update(ticket: dict, updates: dict) -> dict:
    for key, value in updates.items():
        if key in ("编号", "创建时间") and ticket.get(key):
            continue
        ticket[key] = value
    ticket["更新时间"] = datetime.now(timezone.utc).isoformat()
    return ticket

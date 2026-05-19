VALID_LIFECYCLE = ["创建", "执行中", "待验证", "已完成", "归档"]
TRANSITION_MAP = {
    "创建": "执行中",
    "执行中": "待验证",
    "待验证": "已完成",
    "已完成": "归档",
}


async def transition(ticket: dict, target_status: str) -> dict:
    current = ticket.get("状态", "")
    expected = TRANSITION_MAP.get(current)

    if target_status == current:
        return ticket

    if target_status != expected:
        raise ValueError(
            f"状态流转不允许: {current} → {target_status}，"
            f"期望: {current} → {expected}"
        )

    if target_status not in VALID_LIFECYCLE:
        raise ValueError(f"无效状态: {target_status}，必须为 {VALID_LIFECYCLE}")

    ticket["状态"] = target_status
    ticket["更新时间"] = __import__("datetime").datetime.now(
        __import__("datetime").timezone.utc
    ).isoformat()
    return ticket


async def verify_transition_possible(current: str, target: str) -> bool:
    if current not in TRANSITION_MAP:
        return False
    return TRANSITION_MAP[current] == target

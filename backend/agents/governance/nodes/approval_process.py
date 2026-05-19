from typing import Any
import uuid
from datetime import datetime, timezone


APPROVAL_STATUS = {"pending", "in_progress", "approved", "rejected"}
DEFAULT_FLOW = {"type": "single", "steps": ["governance_review"], "notify_admin": True}

_approvals: dict[str, dict] = {}
_flow_configs: dict[str, dict] = {}


async def submit_approval(title: str, content: str, submitter: str) -> dict:
    if not title or len(title) > 200:
        raise ValueError("审批标题长度必须在1-200字符之间")
    if len(content) > 10000:
        raise ValueError("审批内容不能超过10000字符")
    approval_id = f"appr-{uuid.uuid4().hex[:8]}"
    approval = {
        "approval_id": approval_id,
        "title": title,
        "content": content,
        "submitter": submitter,
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "result": None,
    }
    _approvals[approval_id] = approval
    return approval


async def process_approval(approval_id: str, decision: str, reason: str = "") -> dict:
    approval = _approvals.get(approval_id)
    if not approval:
        raise ValueError(f"审批不存在: {approval_id}")
    if decision == "approved":
        approval["status"] = "approved"
        approval["result"] = "approved"
        approval["decided_at"] = datetime.now(timezone.utc).isoformat()
    elif decision == "rejected":
        approval["status"] = "rejected"
        approval["result"] = f"rejected: {reason}" if reason else "rejected"
        approval["rejection_reason"] = reason
        approval["decided_at"] = datetime.now(timezone.utc).isoformat()
    else:
        raise ValueError(f"无效决策: {decision}")
    return approval


async def get_approval_flow_config(flow_type: str) -> dict:
    config = _flow_configs.get(flow_type)
    if not config:
        return {"config": DEFAULT_FLOW, "default_used": True}
    return {"config": config, "default_used": False}


async def process_approval_workflow(state: dict[str, Any]) -> dict[str, Any]:
    approvals = state.get("pending_approvals", [])
    for appr in approvals:
        flow_config = await get_approval_flow_config(appr.get("type", ""))
        if flow_config.get("default_used"):
            pass
    return state

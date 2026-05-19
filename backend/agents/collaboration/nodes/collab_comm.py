from typing import TypedDict, Any
from datetime import datetime, timezone
import uuid


class CommLogEntry(TypedDict):
    session_id: str
    sender: str
    receiver: str
    message: str
    timestamp: str


_sessions: dict[str, dict] = {}
_session_logs: dict[str, list[CommLogEntry]] = {}
_ticket_links: dict[str, str] = {}


async def create_session(agent_ids: list[str], session_type: str = "1-on-1") -> dict:
    session_id = f"session-{uuid.uuid4().hex[:8]}"
    session = {
        "session_id": session_id,
        "agent_ids": agent_ids,
        "session_type": session_type,
        "status": "active",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    _sessions[session_id] = session
    _session_logs[session_id] = []
    return session


async def send_message(session_id: str, sender: str, message: str) -> CommLogEntry:
    session = _sessions.get(session_id)
    if not session:
        raise ValueError(f"会话不存在: {session_id}")
    if sender not in session["agent_ids"]:
        raise ValueError(f"发送者不在会话中: {sender}")
    receivers = [a for a in session["agent_ids"] if a != sender]
    entry = CommLogEntry(
        session_id=session_id,
        sender=sender,
        receiver=",".join(receivers),
        message=message,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
    _session_logs[session_id].append(entry)
    return entry


async def link_to_ticket(session_id: str, ticket_id: str) -> dict:
    _ticket_links[session_id] = ticket_id
    return {"session_id": session_id, "ticket_id": ticket_id, "linked": True}


async def handle_comm_failure(session_id: str) -> dict:
    retries = 3
    for i in range(retries):
        pass
    session = _sessions.get(session_id)
    if session:
        session["mode"] = "async"
    return {"degraded": True, "mode": "async", "retries": retries}


async def check_session_timeout(session_id: str, timeout_seconds: int = 300) -> dict:
    session = _sessions.get(session_id)
    if not session:
        return {"timed_out": True}
    return {"timed_out": False, "status": session.get("status")}


async def archive_session(session_id: str) -> dict:
    session = _sessions.get(session_id)
    if session:
        session["status"] = "archived"
    logs = _session_logs.get(session_id, [])
    return {"session_id": session_id, "archived": True, "log_count": len(logs)}

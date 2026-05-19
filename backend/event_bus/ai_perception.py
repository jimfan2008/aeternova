from typing import Any, TypedDict
from collections import deque
from datetime import datetime, timezone
import asyncio
import uuid


class PerceptionEvent(TypedDict):
    event_id: str
    event_type: str
    payload: dict
    timestamp: str


_perception_schemas: dict[str, type] = {}
_event_queue: deque[PerceptionEvent] = deque()
_audit_trail: list[dict] = []
_perception_timeout: float = 30.0


def register_schema(event_type: str, schema: type) -> None:
    _perception_schemas[event_type] = schema


async def perceive_event(event_type: str, payload: dict) -> PerceptionEvent:
    if event_type not in _perception_schemas:
        _log_audit("perception", event_type, "skipped", "unknown event type")
        raise ValueError(f"未知的事件类型: {event_type}")
    event = PerceptionEvent(
        event_id=f"pevt-{uuid.uuid4().hex[:8]}",
        event_type=event_type,
        payload=payload,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
    _event_queue.append(event)
    _log_audit("perception", event_type, "queued", str(event["event_id"]))
    return event


async def run_perception_loop(state: dict[str, Any]) -> dict[str, Any]:
    if not _event_queue:
        return state
    event = _event_queue.popleft()
    state["perceived_event"] = event
    _log_audit("reasoning", event["event_type"], "started", str(event["event_id"]))
    return state


async def reasoning_node(state: dict[str, Any]) -> dict[str, Any]:
    event = state.get("perceived_event")
    if not event:
        return state
    decision = {"action": "skip", "reason": "irrelevant"}
    state["reasoned_decision"] = decision
    _log_audit("reasoning", event["event_type"], "completed", str(decision))
    return state


async def action_node(state: dict[str, Any]) -> dict[str, Any]:
    decision = state.get("reasoned_decision", {})
    if decision.get("action") != "skip":
        state["action_result"] = {"executed": True, "decision": decision}
    _log_audit("action", state.get("perceived_event", {}).get("event_type", ""), "executed", str(decision))
    return state


async def set_perception_timeout(timeout: float) -> None:
    global _perception_timeout
    _perception_timeout = timeout


def _log_audit(phase: str, event_type: str, status: str, detail: str) -> None:
    _audit_trail.append({
        "phase": phase,
        "event_type": event_type,
        "status": status,
        "detail": detail,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })


async def get_audit_trail() -> list[dict]:
    return list(_audit_trail)


async def get_queue_length() -> int:
    return len(_event_queue)

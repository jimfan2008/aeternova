from typing import Any
from datetime import datetime, timezone
import uuid


_logs: list[dict] = []


async def log_operation(actor: str, action: str, resource: str, result: str,
                         context: dict | None = None) -> dict:
    entry = {
        "log_id": f"log-{uuid.uuid4().hex[:8]}",
        "actor": actor,
        "action": action,
        "resource": resource,
        "result": result,
        "context": context or {},
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "immutable": True,
    }
    _logs.append(entry)
    return entry


async def query_by_time(start_time: str, end_time: str) -> list[dict]:
    return [log for log in _logs if start_time <= log["timestamp"] <= end_time]


async def query_by_agent(agent_id: str) -> list[dict]:
    return [log for log in _logs if log.get("actor") == agent_id]


async def query_by_operation(operation_type: str) -> list[dict]:
    return [log for log in _logs if log.get("action") == operation_type]


async def query_all(limit: int = 100) -> list[dict]:
    return list(_logs[-limit:])


async def index_in_elasticsearch(log_entry: dict) -> dict:
    return {"indexed": True, "log_id": log_entry.get("log_id"), "index": "audit_log"}

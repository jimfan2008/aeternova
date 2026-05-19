from typing import Any
import uuid
from datetime import datetime, timezone


_decisions: list[dict] = []


async def record_decision(content: str, decision_maker: str, ticket_id: str | None = None) -> dict:
    decision_id = f"dec-{uuid.uuid4().hex[:8]}"
    record = {
        "decision_id": decision_id,
        "content": content,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "decision_maker": decision_maker,
        "ticket_id": ticket_id,
        "immutable": True,
    }
    _decisions.append(record)
    return record


async def query_decisions_by_time(start_time: str, end_time: str) -> list[dict]:
    return [d for d in _decisions if start_time <= d["timestamp"] <= end_time]


async def query_decisions_by_governance_user(user_id: str) -> list[dict]:
    return [d for d in _decisions if d.get("decision_maker") == user_id]


async def query_decisions_by_ticket(ticket_id: str) -> list[dict]:
    return [d for d in _decisions if d.get("ticket_id") == ticket_id]

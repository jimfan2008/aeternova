from typing import TypedDict


class EvolutionEntry(TypedDict):
    time: str
    change: str
    source: str


class EvolutionResult(TypedDict):
    agent_id: str
    evolution: list[EvolutionEntry]


_records: dict[str, list[EvolutionEntry]] = {}


async def record_evolution(agent_id: str, change: str, source: str) -> dict:
    from datetime import datetime, timezone
    if agent_id not in _records:
        _records[agent_id] = []
    entry = EvolutionEntry(
        time=datetime.now(timezone.utc).isoformat(),
        change=change,
        source=source,
    )
    _records[agent_id].append(entry)
    return {"agent_id": agent_id, "recorded": True, "entry": entry}


async def get_evolution(agent_id: str) -> EvolutionResult:
    entries = _records.get(agent_id, [])
    return EvolutionResult(agent_id=agent_id, evolution=list(entries))


async def query_evolution_by_timeline(agent_id: str, start_time: str | None = None, end_time: str | None = None) -> EvolutionResult:
    entries = _records.get(agent_id, [])
    if start_time:
        entries = [e for e in entries if e["time"] >= start_time]
    if end_time:
        entries = [e for e in entries if e["time"] <= end_time]
    return EvolutionResult(agent_id=agent_id, evolution=list(entries))

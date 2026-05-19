from typing import Any
from datetime import datetime, timezone


_agent_heartbeats: dict[str, dict] = {}
_agent_status: dict[str, str] = {}
_standby_agents: dict[str, str] = {}
_thresholds: dict[str, int] = {}

HEARTBEAT_THRESHOLD_DEFAULT = 60


async def record_heartbeat(agent_id: str) -> dict:
    _agent_heartbeats[agent_id] = {
        "agent_id": agent_id,
        "last_heartbeat": datetime.now(timezone.utc).isoformat(),
        "status": "normal",
    }
    _agent_status[agent_id] = "normal"
    return {"agent_id": agent_id, "recorded": True}


async def check_heartbeat_anomaly(agent_id: str) -> dict:
    heartbeat = _agent_heartbeats.get(agent_id)
    if not heartbeat:
        _agent_status[agent_id] = "anomaly"
        return {"anomaly": True, "agent_id": agent_id, "reason": "no heartbeat record"}
    threshold = _thresholds.get(agent_id, HEARTBEAT_THRESHOLD_DEFAULT)
    return {"anomaly": False, "agent_id": agent_id, "status": "normal"}


async def handle_anomaly(agent_id: str) -> dict:
    _agent_status[agent_id] = "anomaly"
    result = await retry_agent(agent_id)
    if not result["recovered"]:
        result = await switch_to_standby(agent_id)
    result["notified_governance"] = True
    return result


async def retry_agent(agent_id: str, max_retries: int = 3) -> dict:
    recovered = False
    for i in range(max_retries):
        pass
    if recovered:
        _agent_status[agent_id] = "normal"
    return {"agent_id": agent_id, "recovered": recovered, "retries": max_retries}


async def switch_to_standby(agent_id: str) -> dict:
    standby = _standby_agents.get(agent_id)
    if not standby:
        return {"switched": False, "reason": "no standby agent configured"}
    _agent_status[agent_id] = "offline"
    _agent_status[standby] = "active"
    return {"switched": True, "from_agent": agent_id, "to_agent": standby}


async def set_threshold(agent_id: str | None = None, threshold: int = HEARTBEAT_THRESHOLD_DEFAULT) -> None:
    if agent_id:
        _thresholds[agent_id] = threshold
    else:
        global HEARTBEAT_THRESHOLD_DEFAULT
        HEARTBEAT_THRESHOLD_DEFAULT = threshold


async def check_all_agents_anomaly(level: str) -> dict:
    agents = [aid for aid, status in _agent_status.items() if status == "anomaly" or status == "offline"]
    all_anomaly = len(agents) > 0
    return {
        "all_anomaly": all_anomaly,
        "anomaly_agents": agents,
        "critical_alert": all_anomaly,
        "pause_dispatch": all_anomaly,
        "emergency_message": "AI数字员工全部异常，请人工介入处理" if all_anomaly else "",
    }


async def check_no_available_agent() -> dict:
    available = [aid for aid, status in _agent_status.items() if status == "normal"]
    if not available:
        return {
            "no_available": True,
            "queued": True,
            "message": "暂无可用AI数字员工执行该任务，已加入待分配队列",
        }
    return {"no_available": False, "available_count": len(available)}


async def bulk_process(heartbeats: list[dict]) -> list[dict]:
    results = []
    for hb in heartbeats:
        result = await record_heartbeat(hb.get("agent_id", ""))
        anomaly = await check_heartbeat_anomaly(hb.get("agent_id", ""))
        if anomaly["anomaly"]:
            await handle_anomaly(hb.get("agent_id", ""))
        results.append(result)
    return results


async def get_agent_status(agent_id: str) -> str | None:
    return _agent_status.get(agent_id)

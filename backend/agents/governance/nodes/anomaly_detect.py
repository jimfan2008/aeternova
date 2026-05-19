from typing import Any
import uuid
from datetime import datetime, timezone


_anomalies: list[dict] = []
_deduplication_window: dict[str, datetime] = {}


async def detect_anomalies(state: dict[str, Any]) -> dict[str, Any]:
    dashboard = state.get("dashboard_data", {})
    detected = []
    if dashboard.get("anomaly_count", 0) > 0:
        anomaly = {
            "anomaly_id": f"anm-{uuid.uuid4().hex[:8]}",
            "severity": "low",
            "description": "检测到系统指标异常",
            "source": "AI检测",
            "details": {"指标": dashboard},
            "recommendations": ["检查各系统组件状态"],
            "resolved": False,
        }
        detected.append(anomaly)
    state["anomalies"] = detected
    return state


async def classify_severity(anomaly: dict) -> str:
    return anomaly.get("severity", "low")


async def drill_down(anomaly_id: str) -> dict:
    for anm in _anomalies:
        if anm["anomaly_id"] == anomaly_id:
            return anm
    return {"anomaly_id": anomaly_id, "error": "not found"}


async def deduplicate_anomaly(source: str, window_minutes: int = 5) -> bool:
    now = datetime.now(timezone.utc)
    last = _deduplication_window.get(source)
    if last and (now - last).total_seconds() < window_minutes * 60:
        return False
    _deduplication_window[source] = now
    return True


async def resolve_anomaly(anomaly_id: str) -> dict:
    for anm in _anomalies:
        if anm["anomaly_id"] == anomaly_id:
            anm["resolved"] = True
            return {"anomaly_id": anomaly_id, "resolved": True}
    return {"anomaly_id": anomaly_id, "resolved": False, "error": "not found"}

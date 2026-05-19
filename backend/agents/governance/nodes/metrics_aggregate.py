from typing import Any


async def aggregate_metrics(scope: str, dimension: str = "company") -> dict:
    dashboard = {
        "ai_status": {"active": 10, "inactive": 2, "error": 1},
        "goal_completion": {"rate": 75.5, "total": 20, "completed": 15},
        "cost_usage": {"budget": 100000, "used": 65000, "usage_pct": 65.0},
        "anomaly_count": 3,
        "ticket_stats": {"open": 5, "in_progress": 8, "completed": 42},
    }
    return dashboard


async def aggregate_by_company(company_ids: list[str]) -> dict:
    companies = {}
    for cid in company_ids:
        companies[cid] = await aggregate_metrics(cid, "company")
    return {"dimension": "company", "data": companies}


async def aggregate_by_department(department_ids: list[str]) -> dict:
    departments = {}
    for did in department_ids:
        departments[did] = await aggregate_metrics(did, "department")
    return {"dimension": "department", "data": departments}


async def aggregate_by_time(time_period: str) -> dict:
    return {"dimension": "time", "period": time_period, "data": await aggregate_metrics("all", "time")}


async def aggregate_full_dashboard(state: dict[str, Any]) -> dict[str, Any]:
    scope = state.get("monitoring_scope", "集团")
    dashboard = await aggregate_metrics(scope)
    state["dashboard_data"] = dashboard
    return state


CACHED_DATA: dict[str, Any] = {}
CACHED_TIMESTAMP: str = ""


async def load_with_timeout(scope: str, timeout: float = 5.0) -> dict:
    import asyncio
    try:
        dashboard = await asyncio.wait_for(aggregate_metrics(scope), timeout=timeout)
        global CACHED_DATA, CACHED_TIMESTAMP
        CACHED_DATA = dashboard
        from datetime import datetime, timezone
        CACHED_TIMESTAMP = datetime.now(timezone.utc).isoformat()
        return dashboard
    except asyncio.TimeoutError:
        if CACHED_DATA:
            return {**CACHED_DATA, "cached": True, "cached_at": CACHED_TIMESTAMP}
        return {"error": "timeout", "cached": False}

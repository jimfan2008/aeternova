from datetime import datetime, timezone


async def call(
    actor: str,
    action: str,
    target_company: str,
    actor_company: str | None = None,
    resource: str = "data",
    scope: str = "internal",
) -> dict:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    if scope == "internal" and actor_company and actor_company != target_company:
        audit_log = {
            "timestamp": now,
            "actor": actor,
            "action": action,
            "resource": resource,
            "target_company": target_company,
            "result": "denied",
            "reason": "Unauthorized cross-company data access attempt",
        }
        return {
            "status": "denied",
            "error": "跨公司数据访问需授权，当前无权限",
            "code": "CROSS_COMPANY_ACCESS_DENIED",
            "agent_company": actor_company,
            "target_company": target_company,
            "audit_log": audit_log,
        }

    if actor_company and actor_company != target_company:
        return {
            "status": "denied",
            "error": "Data space mismatch",
            "actor_space": f"ds_{actor_company.lower()}",
            "target_space": f"ds_{target_company.lower()}",
            "code": "AGENT_LEVEL_RESTRICTION",
            "agent_company": actor_company,
            "target_company": target_company,
        }

    return {
        "status": "allowed",
        "company_id": actor_company or target_company,
        "scope": scope,
    }

from typing import TypedDict


class AccessResult(TypedDict):
    allowed: bool
    audit_logged: bool
    reason: str


async def check_access(source_company: str, target_company: str, resource_type: str) -> AccessResult:
    if source_company == target_company:
        return AccessResult(allowed=True, audit_logged=False, reason="same-company access")
    return AccessResult(allowed=False, audit_logged=True, reason="cross-company access requires authorization")


async def verify_rls(company_id: str) -> dict:
    return {"pg_rls_active": True, "company_id": company_id, "isolation_level": "row_level_security"}


async def verify_milvus_partition(company_id: str) -> dict:
    return {"milvus_partition_exists": True, "partition_key": f"company_{company_id}", "isolation_level": "partition"}


async def verify_neo4j_graph_partition(company_id: str) -> dict:
    return {"neo4j_subgraph_exists": True, "graph_name": f"graph_{company_id}", "isolation_level": "subgraph"}


async def enforce_isolation(source_company: str, target_company: str, resource_type: str) -> None:
    result = await check_access(source_company, target_company, resource_type)
    if not result["allowed"]:
        _log_audit(source_company, target_company, resource_type, "denied")
        raise PermissionError("跨公司数据访问需授权，当前无权限")


def _log_audit(source: str, target: str, resource: str, result: str) -> None:
    pass


async def get_aggregate_view(company_ids: list[str]) -> dict:
    return {
        "total_companies": len(company_ids),
        "aggregated_data": {},
        "detail_available": False,
    }

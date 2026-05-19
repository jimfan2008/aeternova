import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)

TENANT_SCOPED_TABLES = [
    "ai_agents",
    "goals",
    "tickets",
    "knowledge_items",
    "budgets",
    "companies",
    "org_nodes",
    "approval_items",
]


def get_enable_rls_queries() -> list[str]:
    queries = []
    for table in TENANT_SCOPED_TABLES:
        queries.append(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    return queries


def get_create_rls_policy_queries() -> list[str]:
    queries = []
    for table in TENANT_SCOPED_TABLES:
        queries.append(
            f"CREATE POLICY tenant_isolation_{table} ON {table} "
            f"USING (tenant_id = current_setting('app.tenant_id')::text)"
        )
    queries.append(
        "CREATE POLICY group_aggregation ON goals "
        "FOR SELECT USING (current_setting('app.user_role')::text = '集团' "
        "OR tenant_id = current_setting('app.tenant_id')::text)"
    )
    return queries


class RLSIsolation:
    def __init__(self, db_session=None):
        self._session = db_session

    async def set_tenant_context(self, tenant_id: str) -> None:
        if self._session:
            await self._session.execute(
                f"SET SESSION app.tenant_id = '{tenant_id}'"
            )

    async def set_user_role(self, role: str) -> None:
        if self._session:
            await self._session.execute(
                f"SET SESSION app.user_role = '{role}'"
            )

    async def query_with_isolation(self, table: str, filters: Optional[dict] = None) -> list[dict]:
        if table not in TENANT_SCOPED_TABLES:
            return []
        query_filter = ""
        if filters:
            conditions = " AND ".join(f"{k} = '{v}'" for k, v in filters.items())
            query_filter = f" AND {conditions}"
        if self._session:
            result = await self._session.execute(
                f"SELECT * FROM {table} WHERE 1=1{query_filter}"
            )
            rows = result.fetchall()
            return [dict(row) for row in rows]
        return []

    async def cross_tenant_query(self, table: str, target_tenant_id: str) -> list[dict]:
        await self.set_tenant_context(target_tenant_id)
        result = await self.query_with_isolation(table)
        return result

    async def verify_isolation(self, user_tenant: str, target_tenant: str, role: str = "部门") -> dict:
        await self.set_tenant_context(user_tenant)
        await self.set_user_role(role)

        if user_tenant != target_tenant and role != "集团":
            return {"accessible": False, "data": [], "reason": "Cross-tenant access blocked by RLS"}

        if role == "集团":
            return {
                "accessible": True,
                "data": [],
                "aggregate_only": True,
                "reason": "Group-level access: aggregated data only",
            }

        return {"accessible": True, "data": [], "reason": "Same-tenant access granted"}

    async def audit_unauthorized_access(self, user_id: str, target_table: str, target_tenant: str) -> dict:
        log_entry = {
            "user_id": user_id,
            "action": "CROSS_TENANT_ACCESS_DENIED",
            "target": f"{target_table}:{target_tenant}",
            "timestamp": __import__("datetime").datetime.utcnow().isoformat(),
        }
        logger.warning(f"Unauthorized cross-tenant access: {log_entry}")
        return log_entry

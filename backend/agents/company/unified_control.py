from typing import TypedDict
import uuid


class PolicySyncResult(TypedDict):
    policy_id: str
    synced_companies: list[str]
    status: str


_policies: dict[str, dict] = {}
_company_list: list[str] = []


def _set_company_list(companies: list[str]) -> None:
    global _company_list
    _company_list = companies


async def sync_policy(policy_name: str, policy_content: str) -> PolicySyncResult:
    policy_id = f"pol-{uuid.uuid4().hex[:8]}"
    policy = {
        "policy_id": policy_id,
        "name": policy_name,
        "content": policy_content,
        "synced_companies": list(_company_list),
        "status": "all_synced",
    }
    _policies[policy_id] = policy
    return PolicySyncResult(
        policy_id=policy_id,
        synced_companies=list(_company_list),
        status="all_synced",
    )


async def update_policy(policy_id: str, policy_name: str, policy_content: str) -> PolicySyncResult:
    policy = _policies.get(policy_id)
    if not policy:
        raise ValueError(f"策略不存在: {policy_id}")
    policy["name"] = policy_name
    policy["content"] = policy_content
    return PolicySyncResult(
        policy_id=policy_id,
        synced_companies=list(policy["synced_companies"]),
        status="all_synced",
    )


async def check_company_compliance(company_id: str) -> dict:
    return {"compliant": True, "active_policies": len(_policies), "company_id": company_id}


async def company_can_override_policy(company_id: str, policy_id: str) -> dict:
    return {"allowed": False, "reason": "各公司不得覆盖集团统一策略"}

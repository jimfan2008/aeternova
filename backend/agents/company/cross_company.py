from typing import TypedDict
import uuid


class CollaborationResult(TypedDict):
    collab_id: str
    from_company: str
    to_company: str
    status: str


_authorizations: dict[str, dict] = {}
_collaborations: dict[str, dict] = {}


async def initiate_collaboration(from_company: str, to_company: str, task_description: str) -> CollaborationResult:
    collab_id = f"col-{uuid.uuid4().hex[:8]}"
    collab = {
        "collab_id": collab_id,
        "from_company": from_company,
        "to_company": to_company,
        "task_description": task_description,
        "status": "pending_authorization",
    }
    _collaborations[collab_id] = collab
    return CollaborationResult(
        collab_id=collab_id,
        from_company=from_company,
        to_company=to_company,
        status="pending_authorization",
    )


async def authorize(collab_id: str) -> dict:
    collab = _collaborations.get(collab_id)
    if not collab:
        raise ValueError(f"协作不存在: {collab_id}")
    collab["status"] = "authorized"
    _authorizations[collab_id] = {
        "collab_id": collab_id,
        "from_company": collab["from_company"],
        "to_company": collab["to_company"],
        "status": "authorized",
        "data_scope": ["shared_task_data"],
    }
    return {"collab_id": collab_id, "status": "authorized"}


async def revoke_authorization(collab_id: str) -> dict:
    auth = _authorizations.get(collab_id)
    if not auth:
        raise ValueError(f"授权不存在: {collab_id}")
    auth["status"] = "revoked"
    collab = _collaborations.get(collab_id)
    if collab:
        collab["status"] = "revoked"
    return {"collab_id": collab_id, "status": "revoked"}


async def check_collaboration_permission(
    collab_id: str, company_id: str, resource_type: str
) -> dict:
    auth = _authorizations.get(collab_id)
    if not auth or auth["status"] != "authorized":
        return {"allowed": False, "reason": "协作未授权"}
    if company_id not in (auth["from_company"], auth["to_company"]):
        return {"allowed": False, "reason": "公司未参与此协作"}
    return {"allowed": True, "scope": auth.get("data_scope", [])}

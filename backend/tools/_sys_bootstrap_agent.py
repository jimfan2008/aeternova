import logging
import uuid
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

VALID_LEVELS = ["集团", "公司", "部门"]
VALID_ROLES = ["执行员", "协调员", "分析师", "管理员", "自定义"]
VALID_STATUSES = ["启用", "停用", "注销"]

TEMPLATES = {
    "governance_admin": {
        "name": "Governance Agent",
        "角色": "管理员",
        "所属层级": "集团",
        "能力标签": ["系统管理", "治理监督"],
    },
    "governance_manager": {
        "name": "Governance Manager",
        "角色": "管理员",
        "所属层级": "集团",
        "能力标签": ["治理监督"],
    },
    "operations_agent": {
        "name": "Operations Agent",
        "角色": "执行员",
        "所属层级": "公司",
        "能力标签": ["运维"],
    },
}


async def call(
    template: str | None = None,
    name: str | None = None,
    level: str | None = None,
    role: str | None = None,
    capabilities: list[str] | None = None,
) -> dict:
    agent_name = name
    if template and template not in TEMPLATES:
        return {
            "status": "error",
            "error": f"Template '{template}' not found",
            "available_templates": list(TEMPLATES.keys()),
        }

    if template and not agent_name:
        agent_name = TEMPLATES[template]["name"]

    agent_level = level or (TEMPLATES[template]["所属层级"] if template else "集团")
    agent_role = role or (TEMPLATES[template]["角色"] if template else "执行员")
    agent_capabilities = capabilities or (TEMPLATES[template]["能力标签"] if template else [])

    if agent_level not in VALID_LEVELS:
        return {"status": "error", "error": f"Invalid level '{agent_level}'", "valid_levels": VALID_LEVELS}
    if agent_role not in VALID_ROLES:
        return {"status": "error", "error": f"Invalid role '{agent_role}'", "valid_roles": VALID_ROLES}

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    agent_id = str(uuid.uuid4())

    agent = {
        "id": agent_id,
        "name": agent_name or f"Agent-{agent_id[:8]}",
        "编号": f"AGT-{agent_id[:5].upper()}",
        "所属层级": agent_level,
        "角色": agent_role,
        "能力标签": agent_capabilities,
        "状态": "启用",
        "创建时间": now,
        "更新时间": now,
    }

    try:
        from backend.infrastructure.connections import get_pg_session
        from backend.models.postgresql_models import AIAgent
        from sqlalchemy import select

        async with get_pg_session() as session:
            db_agent = AIAgent(
                id=agent_id,
                name=agent["name"],
                code=agent["编号"],
                level=agent_level,
                role=agent_role,
                capabilities=",".join(agent_capabilities),
                status="启用",
            )
            session.add(db_agent)
            await session.commit()
            logger.info("Agent %s persisted to PostgreSQL", agent["编号"])
    except Exception as e:
        logger.warning("Failed to persist agent to PostgreSQL: %s. Using in-memory only.", e)

    result = {"status": "ok", "agent": agent}
    if template:
        result["template_used"] = template
    return result

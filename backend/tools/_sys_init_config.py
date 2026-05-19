import logging

logger = logging.getLogger(__name__)

CONFIG_GROUPS = ["database", "llm", "knowledge", "auth", "system"]


async def call() -> dict:
    result = {}
    for group in CONFIG_GROUPS:
        try:
            info = await _init_group(group)
            result[group] = info
        except Exception as e:
            logger.error("Init failed for %s: %s", group, e)
            result[group] = {"status": "failed", "error": str(e)}
    return result


async def _init_group(group: str) -> dict:
    if group == "database":
        from backend.infrastructure.connections import init_pg
        try:
            await init_pg()
            return {"status": "ok", "details": "PostgreSQL pool initialized"}
        except Exception as e:
            return {"status": "failed", "error": str(e)}

    if group == "llm":
        from backend.config import get_llm, settings
        llm = get_llm()
        if llm:
            return {"status": "ok", "details": f"LLM initialized: {settings.llm.provider}/{settings.llm.model}"}
        return {"status": "ok", "details": "LLM not configured (api_key missing), will use mock"}

    if group == "knowledge":
        inits = []
        from backend.infrastructure.connections import init_milvus, init_neo4j
        try:
            await init_milvus()
            inits.append("milvus:ok")
        except Exception as e:
            inits.append(f"milvus:failed({e})")
        try:
            await init_neo4j()
            inits.append("neo4j:ok")
        except Exception as e:
            inits.append(f"neo4j:failed({e})")
        return {"status": "ok", "details": ", ".join(inits)}

    if group == "auth":
        return {"status": "ok", "details": "JWT+2FA auth configured"}

    if group == "system":
        from backend.infrastructure.connections import init_redis, init_kafka, init_minio
        inits = []
        try:
            await init_redis()
            inits.append("redis:ok")
        except Exception as e:
            inits.append(f"redis:failed({e})")
        try:
            await init_kafka()
            inits.append("kafka:ok")
        except Exception as e:
            inits.append(f"kafka:failed({e})")
        try:
            await init_minio()
            inits.append("minio:ok")
        except Exception as e:
            inits.append(f"minio:failed({e})")
        return {"status": "ok", "details": ", ".join(inits)}

    return {"status": "ok"}

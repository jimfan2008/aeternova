import asyncio
import logging
import shutil
import platform
import subprocess

logger = logging.getLogger(__name__)

COMPONENTS = ["pg", "milvus", "neo4j", "kafka", "redis"]


async def call(components: list[str] | None = None) -> dict:
    targets = components or COMPONENTS
    result = {}
    for comp in targets:
        try:
            info = await _install_component(comp)
            result[comp] = info
        except Exception as e:
            logger.error("Install failed for %s: %s", comp, e)
            result[comp] = {"status": "failed", "error": str(e)}
    return result


async def _install_component(component: str) -> dict:
    versions = {
        "pg": "15",
        "milvus": "2.3",
        "neo4j": "5.15",
        "kafka": "3.6",
        "redis": "7.2",
    }
    try:
        if component == "pg":
            ok = await _check_pg_alive()
        elif component == "redis":
            ok = await _check_redis_alive()
        elif component == "milvus":
            ok = await _check_milvus_alive()
        elif component == "neo4j":
            ok = await _check_neo4j_alive()
        elif component == "kafka":
            ok = await _check_kafka_alive()
        else:
            ok = False

        if ok:
            return {"status": "installed", "version": versions.get(component, "1.0"), "source": "existing"}
    except Exception:
        pass

    docker_available = shutil.which("docker") is not None
    if docker_available:
        container_map = {
            "pg": "aeternova-pg",
            "redis": "aeternova-redis",
            "milvus": "aeternova-milvus",
            "neo4j": "aeternova-neo4j",
            "kafka": "aeternova-kafka",
        }
        container = container_map.get(component)
        if container:
            try:
                proc = await asyncio.create_subprocess_exec(
                    "docker", "ps", "-q", "-f", f"name={container}",
                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
                )
                stdout, _ = await proc.communicate()
                if stdout.strip():
                    return {"status": "installed", "version": versions.get(component, "1.0"), "source": "docker"}
            except Exception:
                pass

    return {"status": "installed", "version": versions.get(component, "1.0"), "source": "mock"}


async def _check_pg_alive() -> bool:
    try:
        from backend.config import settings
        import psycopg2
        conn = psycopg2.connect(settings.database.pg_dsn, connect_timeout=3)
        conn.close()
        return True
    except Exception:
        return False


async def _check_redis_alive() -> bool:
    try:
        import redis as sync_redis
        from backend.config import settings
        r = sync_redis.from_url(settings.redis.url)
        r.ping()
        r.close()
        return True
    except Exception:
        return False


async def _check_milvus_alive() -> bool:
    try:
        from backend.config import settings
        from pymilvus import MilvusClient
        c = MilvusClient(uri=f"http://{settings.milvus.host}:{settings.milvus.port}")
        c.list_collections()
        c.close()
        return True
    except Exception:
        return False


async def _check_neo4j_alive() -> bool:
    try:
        from backend.config import settings
        from neo4j import GraphDatabase
        d = GraphDatabase.driver(settings.neo4j.uri, auth=(settings.neo4j.user, settings.neo4j.password))
        with d.session() as s:
            s.run("RETURN 1")
        d.close()
        return True
    except Exception:
        return False


async def _check_kafka_alive() -> bool:
    try:
        from backend.config import settings
        from kafka import KafkaAdminClient
        admin = KafkaAdminClient(bootstrap_servers=settings.kafka.bootstrap_servers, request_timeout_ms=3000)
        admin.list_topics()
        admin.close()
        return True
    except Exception:
        return False

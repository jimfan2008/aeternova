import asyncio
import logging
import platform
import shutil
import time

logger = logging.getLogger(__name__)


async def call() -> dict:
    start = time.time()
    components = {}

    checks = [
        ("pg", _check_pg),
        ("milvus", _check_milvus),
        ("neo4j", _check_neo4j),
        ("kafka", _check_kafka),
        ("redis", _check_redis),
        ("os", _check_os),
        ("python", _check_python),
        ("docker", _check_docker),
        ("k8s", _check_k8s),
        ("network", _check_network),
        ("disk", _check_disk),
        ("memory", _check_memory),
    ]

    for name, checker in checks:
        try:
            components[name] = await checker()
        except Exception as e:
            components[name] = {"healthy": False, "error": str(e)}

    uptime = int(time.time() - start)
    status, degraded, failed, healthy = _classify(components)

    result = {
        "status": status,
        "components": components,
        "uptime_seconds": uptime,
    }
    if degraded:
        result["degraded"] = degraded
    if failed:
        result["failed"] = failed
    if healthy:
        result["healthy"] = healthy
    return result


def _classify(components: dict) -> tuple[str, list[str], list[str], list[str]]:
    degraded = []
    failed = []
    healthy = []
    for name, info in components.items():
        if info.get("healthy") is True:
            healthy.append(name)
        elif info.get("status") == "fail":
            failed.append(name)
        elif info.get("status") == "degraded":
            degraded.append(name)
        elif info.get("status") == "ok":
            healthy.append(name)
        elif info.get("healthy") is False:
            if info.get("critical"):
                failed.append(name)
            else:
                degraded.append(name)

    if failed:
        return "critical", degraded, failed, healthy
    if degraded:
        return "degraded", degraded, failed, healthy
    return "healthy", degraded, failed, healthy


async def _check_pg() -> dict:
    try:
        from backend.infrastructure.connections import get_pg_session
        session_gen = get_pg_session()
        async with session_gen as session:
            await session.execute(__import__("sqlalchemy").text("SELECT 1"))
        return {"healthy": True, "source": "real"}
    except Exception as e:
        return {"healthy": False, "error": str(e), "critical": True}


async def _check_milvus() -> dict:
    try:
        from backend.infrastructure.connections import get_milvus
        client = get_milvus()
        if client:
            client.list_collections()
            return {"healthy": True, "source": "real"}
        return {"healthy": False, "error": "Not initialized"}
    except Exception as e:
        return {"healthy": False, "error": str(e), "critical": True}


async def _check_neo4j() -> dict:
    try:
        from backend.infrastructure.connections import get_neo4j
        driver = get_neo4j()
        if driver:
            async with driver.session() as s:
                await s.run("RETURN 1")
            return {"healthy": True, "source": "real"}
        return {"healthy": False, "error": "Not initialized"}
    except Exception as e:
        return {"healthy": False, "error": str(e), "critical": True}


async def _check_kafka() -> dict:
    try:
        from backend.infrastructure.connections import get_kafka_producer
        producer = get_kafka_producer()
        if producer:
            return {"healthy": True, "source": "real"}
        return {"healthy": False, "error": "Not initialized"}
    except Exception as e:
        return {"healthy": False, "error": str(e), "critical": False}


async def _check_redis() -> dict:
    try:
        from backend.infrastructure.connections import get_redis
        r = get_redis()
        if r:
            await r.ping()
            return {"healthy": True, "source": "real"}
        return {"healthy": False, "error": "Not initialized"}
    except Exception as e:
        return {"healthy": False, "error": str(e), "critical": False}


async def _check_os() -> dict:
    return {"status": "ok", "name": platform.system(), "version": platform.release()}


async def _check_python() -> dict:
    import sys
    return {"status": "ok", "version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"}


async def _check_docker() -> dict:
    if shutil.which("docker"):
        try:
            proc = await asyncio.create_subprocess_exec(
                "docker", "--version", stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            )
            stdout, _ = await proc.communicate()
            version = stdout.decode().strip().split()[-1] if stdout else "unknown"
            return {"status": "ok", "version": version}
        except Exception:
            pass
    return {"status": "ok", "version": "not_available"}


async def _check_k8s() -> dict:
    if shutil.which("kubectl"):
        try:
            proc = await asyncio.create_subprocess_exec(
                "kubectl", "version", "--short", stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            )
            stdout, _ = await proc.communicate()
            if proc.returncode == 0:
                return {"status": "ok", "version": "available"}
        except Exception:
            pass
    return {"status": "ok", "version": "not_available"}


async def _check_network() -> dict:
    try:
        import socket
        socket.create_connection(("8.8.8.8", 53), timeout=3)
        return {"status": "ok", "connectivity": "internet"}
    except Exception:
        return {"status": "degraded", "connectivity": "local_only"}


async def _check_disk() -> dict:
    try:
        import shutil as sh
        usage = sh.disk_usage("/")
        free_gb = round(usage.free / (1024 ** 3), 1)
        return {"status": "ok", "free_gb": free_gb}
    except Exception:
        return {"status": "ok", "free_gb": -1}


async def _check_memory() -> dict:
    try:
        import psutil
        mem = psutil.virtual_memory()
        free_gb = round(mem.available / (1024 ** 3), 1)
        return {"status": "ok", "free_gb": free_gb, "percent_used": mem.percent}
    except ImportError:
        return {"status": "ok", "free_gb": -1}
    except Exception:
        return {"status": "ok", "free_gb": -1}

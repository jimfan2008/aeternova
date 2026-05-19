import logging
from typing import Optional

logger = logging.getLogger(__name__)

_pg_pool = None
_redis_client = None
_milvus_client = None
_neo4j_driver = None
_kafka_producer = None
_minio_client = None


async def init_pg(dsn: str = None, pool_size: int = 20, max_overflow: int = 10):
    global _pg_pool
    from backend.config import settings
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
    from sqlalchemy.orm import sessionmaker

    dsn = dsn or settings.database.pg_dsn
    if "postgresql+asyncpg://" not in dsn:
        dsn = dsn.replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(dsn, pool_size=pool_size, max_overflow=max_overflow, echo=settings.debug)
    _pg_pool = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    logger.info("PostgreSQL pool initialized")
    return _pg_pool


def get_pg_session():
    if _pg_pool is None:
        raise RuntimeError("PostgreSQL not initialized. Call init_pg() first.")
    return _pg_pool()


def get_pg_pool():
    if _pg_pool is None:
        raise RuntimeError("PostgreSQL not initialized. Call init_pg() first.")
    return _pg_pool


async def init_redis(url: str = None):
    global _redis_client
    import redis.asyncio as aioredis
    from backend.config import settings

    url = url or settings.redis.url
    _redis_client = aioredis.from_url(url, decode_responses=True)
    await _redis_client.ping()
    logger.info("Redis client initialized")
    return _redis_client


def get_redis():
    return _redis_client


async def init_milvus(host: str = None, port: int = None):
    global _milvus_client
    from pymilvus import MilvusClient
    from backend.config import settings

    host = host or settings.milvus.host
    port = port or settings.milvus.port
    _milvus_client = MilvusClient(uri=f"http://{host}:{port}")
    logger.info("Milvus client initialized")
    return _milvus_client


def get_milvus():
    return _milvus_client


async def init_neo4j(uri: str = None, user: str = None, password: str = None):
    global _neo4j_driver
    from neo4j import AsyncGraphDatabase
    from backend.config import settings

    uri = uri or settings.neo4j.uri
    user = user or settings.neo4j.user
    password = password or settings.neo4j.password
    _neo4j_driver = AsyncGraphDatabase.driver(uri, auth=(user, password))
    await _neo4j_driver.verify_connectivity()
    logger.info("Neo4j driver initialized")
    return _neo4j_driver


def get_neo4j():
    return _neo4j_driver


async def init_kafka(bootstrap_servers: str = None):
    global _kafka_producer
    from aiokafka import AIOKafkaProducer
    from backend.config import settings

    bootstrap_servers = bootstrap_servers or settings.kafka.bootstrap_servers
    _kafka_producer = AIOKafkaProducer(bootstrap_servers=bootstrap_servers)
    await _kafka_producer.start()
    logger.info("Kafka producer initialized")
    return _kafka_producer


def get_kafka_producer():
    return _kafka_producer


async def init_minio(endpoint: str = None, access_key: str = None, secret_key: str = None):
    global _minio_client
    from minio import Minio
    from backend.config import settings

    endpoint = endpoint or settings.minio.endpoint
    access_key = access_key or settings.minio.access_key
    secret_key = secret_key or settings.minio.secret_key
    _minio_client = Minio(endpoint, access_key=access_key, secret_key=secret_key, secure=False)
    if not _minio_client.bucket_exists(settings.minio.bucket):
        _minio_client.make_bucket(settings.minio.bucket)
    logger.info("MinIO client initialized")
    return _minio_client


def get_minio():
    return _minio_client


async def init_all():
    from backend.config import settings
    results = {}
    try:
        results["pg"] = await init_pg()
    except Exception as e:
        logger.warning("PostgreSQL init failed: %s", e)
        results["pg"] = None
    try:
        results["redis"] = await init_redis()
    except Exception as e:
        logger.warning("Redis init failed: %s", e)
        results["redis"] = None
    try:
        results["milvus"] = await init_milvus()
    except Exception as e:
        logger.warning("Milvus init failed: %s", e)
        results["milvus"] = None
    try:
        results["neo4j"] = await init_neo4j()
    except Exception as e:
        logger.warning("Neo4j init failed: %s", e)
        results["neo4j"] = None
    try:
        results["kafka"] = await init_kafka()
    except Exception as e:
        logger.warning("Kafka init failed: %s", e)
        results["kafka"] = None
    try:
        results["minio"] = await init_minio()
    except Exception as e:
        logger.warning("MinIO init failed: %s", e)
        results["minio"] = None
    return results


async def shutdown_all():
    global _pg_pool, _redis_client, _milvus_client, _neo4j_driver, _kafka_producer, _minio_client
    if _kafka_producer:
        await _kafka_producer.stop()
        _kafka_producer = None
    if _neo4j_driver:
        await _neo4j_driver.close()
        _neo4j_driver = None
    if _redis_client:
        await _redis_client.close()
        _redis_client = None
    _pg_pool = None
    _milvus_client = None
    _minio_client = None
    logger.info("All infrastructure connections closed")

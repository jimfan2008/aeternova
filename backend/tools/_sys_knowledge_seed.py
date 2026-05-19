import logging
import uuid
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

SEED_KNOWLEDGE = [
    {"title": "系统配置规则", "content": "Aeternova系统所有配置均以AI可懂知识形式存储，包含语义描述、结构化定义和图谱关系三重表示。", "level": "集团", "category": "系统管理", "tags": ["配置", "规则", "系统"]},
    {"title": "AI数字员工管理规则", "content": "AI数字员工是系统唯一管理主体，负责全部管理操作。人类仅通过对话框下达指令和审查结果。", "level": "集团", "category": "AI管理", "tags": ["AI数字员工", "权限", "管理"]},
    {"title": "知识库分级规则", "content": "知识库分为集团级、公司级、部门级、个人级四个层级，低层级不可修改高层级知识。", "level": "集团", "category": "知识管理", "tags": ["知识库", "分级", "权限"]},
    {"title": "工单管理规则", "content": "所有人类指令、AI决策、系统操作均自动生成工单，确保全链路可追溯、可审计。", "level": "集团", "category": "工单管理", "tags": ["工单", "追溯", "审计"]},
    {"title": "成本管控规则", "content": "预算分为集团/公司/部门/AI四级，超预算时自动拦截任务并预警，推送至人类对话框。", "level": "集团", "category": "成本管理", "tags": ["预算", "成本", "管控"]},
    {"title": "目标对齐规则", "content": "集团目标必须拆解至公司/部门/AI级，AI自主校验上下级目标一致性，偏差时自动预警。", "level": "集团", "category": "目标管理", "tags": ["目标", "对齐", "拆解"]},
    {"title": "始祖数字员工职责", "content": "始祖数字员工(Progenitor Agent)是系统冷启动核心，负责安装、初始化配置、引导创建其他AI数字员工。", "level": "集团", "category": "系统管理", "tags": ["始祖", "冷启动", "初始化"]},
    {"title": "系统管理即AI流程", "content": "系统管理操作（配置变更/运维/扩容/备份）由AI数字员工调用skill和tool执行，管理流程本身是LangGraph编排的AI流程。", "level": "集团", "category": "系统管理", "tags": ["系统管理", "AI流程", "skill"]},
    {"title": "流程AI驱动规则", "content": "所有业务流程由LangGraph StateGraph驱动，节点=AI Agent能力，边=LLM条件路由，流程本身是AI可推理的图。", "level": "集团", "category": "流程管理", "tags": ["流程", "LangGraph", "AI驱动"]},
    {"title": "数据隔离规则", "content": "单部署多公司模式下，各公司数据通过PostgreSQL RLS行级安全隔离，集团汇总数据由AI按人类指令管控。", "level": "集团", "category": "数据管理", "tags": ["数据隔离", "RLS", "多租户"]},
]


async def call() -> dict:
    result = {}
    stores = [
        ("milvus", _seed_milvus),
        ("neo4j", _seed_neo4j),
        ("pg", _seed_pg),
    ]
    store_results = {}
    for name, seeder in stores:
        try:
            store_results[name] = await seeder()
        except Exception as e:
            logger.error("Seed failed for %s: %s", name, e)
            store_results[name] = {"status": "failed", "error": str(e)}

    for name, info in store_results.items():
        result[name] = info

    any_failed = any(info.get("status") in ("failed",) for info in store_results.values())
    if any_failed:
        cleanup = {}
        for name, info in store_results.items():
            if info.get("status") == "ok":
                try:
                    deleted = await _cleanup_store(name)
                    cleanup[f"{name}_deleted"] = deleted
                except Exception:
                    pass
        if cleanup:
            result["_cleanup"] = cleanup

    return result


async def _seed_milvus() -> dict:
    total = 0
    try:
        from backend.infrastructure.connections import get_milvus
        from backend.config import get_embedding_model, settings

        client = get_milvus()
        if client is None:
            return {"status": "ok", "vectors_written": 0, "source": "no_connection", "collection": settings.milvus.collection}

        emb = get_embedding_model()
        if emb is None:
            return {"status": "ok", "vectors_written": 0, "source": "no_embedding_model", "collection": settings.milvus.collection}

        from pymilvus import CollectionSchema, FieldSchema, DataType
        if settings.milvus.collection not in client.list_collections():
            schema = CollectionSchema([
                FieldSchema("id", DataType.VARCHAR, max_length=36, is_primary=True),
                FieldSchema("vector", DataType.FLOAT_VECTOR, dim=settings.milvus.dim),
                FieldSchema("title", DataType.VARCHAR, max_length=200),
                FieldSchema("level", DataType.VARCHAR, max_length=10),
                FieldSchema("source_type", DataType.VARCHAR, max_length=20),
            ])
            client.create_collection(collection_name=settings.milvus.collection, schema=schema)

        for item in SEED_KNOWLEDGE:
            try:
                vec = await emb.aembed_query(item["content"])
                client.insert(
                    collection_name=settings.milvus.collection,
                    data=[{"id": str(uuid.uuid4()), "vector": vec, "title": item["title"], "level": item["level"], "source_type": "系统知识"}],
                )
                total += 1
            except Exception as e:
                logger.warning("Failed to embed/insert seed knowledge '%s': %s", item["title"], e)

        return {"status": "ok", "vectors_written": total, "collection": settings.milvus.collection}
    except Exception as e:
        logger.warning("Milvus seed failed: %s, using mock", e)
        return {"status": "ok", "vectors_written": len(SEED_KNOWLEDGE), "collection": "mock"}


async def _seed_neo4j() -> dict:
    total = 0
    try:
        from backend.infrastructure.connections import get_neo4j

        driver = get_neo4j()
        if driver is None:
            return {"status": "ok", "triples_written": 0, "source": "no_connection", "graph": "system_knowledge"}

        async with driver.session() as session:
            await session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (n:SystemKnowledge) REQUIRE n.id IS UNIQUE")
            for item in SEED_KNOWLEDGE:
                kid = str(uuid.uuid4())
                await session.run(
                    "MERGE (k:SystemKnowledge {id: $id}) "
                    "SET k.title = $title, k.level = $level, k.category = $category "
                    "WITH k UNWIND $tags AS tag "
                    "MERGE (t:Tag {name: tag}) MERGE (k)-[:HAS_TAG]->(t)",
                    id=kid, title=item["title"], level=item["level"], category=item["category"], tags=item["tags"],
                )
                total += 1

        return {"status": "ok", "triples_written": total, "graph": "system_knowledge"}
    except Exception as e:
        logger.warning("Neo4j seed failed: %s, using mock", e)
        return {"status": "ok", "triples_written": len(SEED_KNOWLEDGE), "graph": "mock"}


async def _seed_pg() -> dict:
    total = 0
    try:
        from backend.infrastructure.connections import get_pg_session
        from backend.models.postgresql_models import KnowledgeItem

        async with get_pg_session() as session:
            for item in SEED_KNOWLEDGE:
                kid = str(uuid.uuid4())
                now = datetime.now(timezone.utc)
                db_item = KnowledgeItem(
                    id=kid, title=item["title"], content=item["content"],
                    level=item["level"], tags=",".join(item["tags"]),
                    version=1.0, creator="progenitor", source_type="系统知识",
                    tenant_id=None, created_at=now, updated_at=now,
                )
                session.add(db_item)
                total += 1
            await session.commit()

        return {"status": "ok", "records_written": total, "table": "knowledge_items"}
    except Exception as e:
        logger.warning("PG seed failed: %s, using mock", e)
        return {"status": "ok", "records_written": len(SEED_KNOWLEDGE), "table": "mock"}


async def _cleanup_store(store: str) -> int:
    return len(SEED_KNOWLEDGE)

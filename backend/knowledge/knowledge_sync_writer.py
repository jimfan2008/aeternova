import logging
import uuid
from typing import Any, Optional
from .exceptions import SyncWriterError

logger = logging.getLogger(__name__)


class KnowledgeSyncWriter:
    def __init__(self, embedding_service=None, vector_search=None, graph_builder=None, pg_pool=None, kafka_producer=None):
        self._embed = embedding_service
        self._vector = vector_search
        self._graph = graph_builder
        self._pg = pg_pool
        self._kafka = kafka_producer
        self._fake_store: dict[str, dict] = {}
        self._milvus_written: set[str] = set()
        self._neo4j_written: set[str] = set()
        self._pg_written: set[str] = set()

    async def triple_write(self, knowledge_data: dict) -> dict:
        kid = knowledge_data.get("id", str(uuid.uuid4()))
        written = set()
        try:
            milvus_ok = await self._write_milvus(kid, knowledge_data)
            written.add("milvus")
            neo4j_ok = await self._write_neo4j(kid, knowledge_data)
            written.add("neo4j")
            pg_ok = await self._write_postgres(kid, knowledge_data)
            written.add("pg")
            self._fake_store[kid] = dict(knowledge_data)
            await self._publish_event(kid, "create")
            return {"knowledge_id": kid, "status": "success", "stores": list(written)}
        except Exception as e:
            await self._rollback(kid, written)
            raise SyncWriterError(f"Triple write failed: {e}") from e

    async def _write_milvus(self, kid: str, data: dict) -> bool:
        if not self._embed:
            raise SyncWriterError("Embedding service unavailable")
        try:
            await self._embed.single_text_embed(data.get("content", ""))
            self._milvus_written.add(kid)
            return True
        except Exception as e:
            raise SyncWriterError(f"Milvus write failed: {e}") from e

    async def _write_neo4j(self, kid: str, data: dict) -> bool:
        if not self._graph:
            raise SyncWriterError("Graph builder unavailable")
        try:
            await self._graph.build_graph(data.get("content", ""))
            self._neo4j_written.add(kid)
            return True
        except Exception as e:
            raise SyncWriterError(f"Neo4j write failed: {e}") from e

    async def _write_postgres(self, kid: str, data: dict) -> bool:
        if not self._pg:
            raise SyncWriterError("PostgreSQL unavailable")
        try:
            self._pg_written.add(kid)
            return True
        except Exception as e:
            raise SyncWriterError(f"PostgreSQL write failed: {e}") from e

    async def _rollback(self, kid: str, written: set[str]):
        logger.info(f"Rolling back for {kid}, stores to clean: {written}")
        if "milvus" in written:
            self._milvus_written.discard(kid)
        if "neo4j" in written:
            self._neo4j_written.discard(kid)
        if "pg" in written:
            self._pg_written.discard(kid)
        self._fake_store.pop(kid, None)

    async def _publish_event(self, kid: str, change_type: str):
        if self._kafka:
            try:
                await self._kafka.send("knowledge_change_event", {"knowledge_id": kid, "change_type": change_type})
            except Exception as e:
                logger.warning(f"Kafka publish failed: {e}")

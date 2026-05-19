import logging
import uuid
from typing import Any, Optional
from .exceptions import SystemKnowledgeError

logger = logging.getLogger(__name__)

KNOWLEDGE_TYPES = {"SystemConfig", "BusinessRule", "FlowDefinition", "MetaSchema", "ProgenitorState", "SysMgmtRecord"}


class SystemKnowledgeService:
    def __init__(self, embedding_service=None, vector_search=None, graph_query=None, pg_pool=None):
        self._embed = embedding_service
        self._vector = vector_search
        self._graph = graph_query
        self._pg = pg_pool
        self._store: dict[str, dict] = {}

    async def system_knowledge_write(self, data: dict) -> dict:
        ktype = data.get("knowledge_type", "SystemConfig")
        if ktype not in KNOWLEDGE_TYPES:
            raise SystemKnowledgeError(f"Unknown knowledge_type: {ktype}")
        kid = str(uuid.uuid4())
        item = {
            "id": kid,
            "knowledge_type": ktype,
            "semantic_repr": data.get("semantic_repr", ""),
            "structured_repr": data.get("structured_repr", ""),
            "graph_repr": data.get("graph_repr", ""),
            "version": 1,
            "change_reason": data.get("change_reason", ""),
            "changed_by": data.get("changed_by", "system"),
            "changed_via_ticket": data.get("changed_via_ticket", ""),
            "depends_on": data.get("depends_on", []),
            "depended_by": [],
            "status": "有效",
            "created_at": "2026-05-15T00:00:00Z",
            "updated_at": "2026-05-15T00:00:00Z",
        }
        self._store[kid] = item
        return item

    async def system_knowledge_read(self, query: str, knowledge_type: Optional[str] = None, top_k: int = 10) -> list[dict]:
        results = list(self._store.values())
        if knowledge_type:
            results = [r for r in results if r.get("knowledge_type") == knowledge_type]
        if query:
            results = [r for r in results if query.lower() in r.get("semantic_repr", "").lower()]
        return results[:top_k]

    async def system_knowledge_query(self, query: str) -> list[dict]:
        return await self.system_knowledge_read(query)

    async def query_graph_relation(self, query_text: str) -> list[dict]:
        return await self.system_knowledge_read(query_text)

    async def query_dependency_chain(self, knowledge_id: str) -> dict:
        item = self._store.get(knowledge_id)
        if not item:
            return {"dependents": [], "dependencies": []}
        return {
            "dependents": item.get("depended_by", []),
            "dependencies": item.get("depends_on", []),
        }

    async def query_impact_analysis(self, knowledge_id: str) -> dict:
        return await self.query_dependency_chain(knowledge_id)

import logging
import uuid
from typing import Any, Optional
from .exceptions import KnowledgeNotFoundError, ValidationError, VersionConflictError

logger = logging.getLogger(__name__)

VALID_LEVELS = {"集团", "公司", "部门", "个人"}
VALID_SOURCE_TYPES = {"人工上传", "AI蒸馏", "外部采集-缺失补全", "外部采集-需求预判"}


class KnowledgeService:
    def __init__(self, embedding_service=None, vector_search=None, graph_builder=None, pg_pool=None):
        self._embed = embedding_service
        self._vector = vector_search
        self._graph = graph_builder
        self._pg = pg_pool
        self._store: dict[str, dict] = {}
        self._version_store: dict[str, list[dict]] = {}

    async def create_knowledge(self, data: dict) -> dict:
        title = data.get("title", "")
        if not title or len(title) < 1:
            raise ValidationError("Title must be at least 1 character")
        if len(title) > 200:
            raise ValidationError("Title must not exceed 200 characters")
        content = data.get("content", "")
        if len(content) > 50000:
            raise ValidationError("Content must not exceed 50000 characters")
        level = data.get("level", "集团")
        if level not in VALID_LEVELS:
            raise ValidationError(f"Invalid level: {level}. Must be one of {VALID_LEVELS}")

        kid = str(uuid.uuid4())
        now = "2026-05-15T00:00:00Z"
        item = {
            "id": kid,
            "title": title,
            "content": content,
            "level": level,
            "tags": data.get("tags", []),
            "category": data.get("category", ""),
            "source_type": data.get("source_type", "人工上传"),
            "creator_id": data.get("creator_id", ""),
            "version": "1.0",
            "company_id": data.get("company_id"),
            "department_id": data.get("department_id"),
            "status": "有效",
            "created_at": now,
            "updated_at": now,
        }
        self._store[kid] = item
        self._version_store[kid] = [dict(item)]
        return item

    async def get_knowledge(self, knowledge_id: str) -> dict:
        item = self._store.get(knowledge_id)
        if not item:
            raise KnowledgeNotFoundError(f"Knowledge {knowledge_id} not found")
        return item

    async def update_knowledge(self, knowledge_id: str, data: dict) -> dict:
        item = self._store.get(knowledge_id)
        if not item:
            raise KnowledgeNotFoundError(f"Knowledge {knowledge_id} not found")
        current_version = float(item["version"])
        if "expected_version" in data and data["expected_version"] != item["version"]:
            raise VersionConflictError(
                f"Version conflict: expected {data['expected_version']}, current {item['version']}"
            )
        for field in ("title", "content", "tags", "category"):
            if field in data:
                item[field] = data[field]
        item["version"] = f"{int(current_version) + 1}.0"
        item["updated_at"] = "2026-05-15T00:00:00Z"
        self._version_store.setdefault(knowledge_id, []).append(dict(item))
        self._store[knowledge_id] = item
        return item

    async def delete_knowledge(self, knowledge_id: str):
        if knowledge_id not in self._store:
            raise KnowledgeNotFoundError(f"Knowledge {knowledge_id} not found")
        del self._store[knowledge_id]
        self._version_store.pop(knowledge_id, None)

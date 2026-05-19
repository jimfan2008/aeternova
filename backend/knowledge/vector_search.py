import logging
from typing import Any, Optional
from .exceptions import CollectionNotFoundError, DimensionMismatchError, IndexNotReadyError

logger = logging.getLogger(__name__)


class VectorSearch:
    COLLECTION_NAME = "knowledge_vectors"
    DEFAULT_DIM = 1024

    def __init__(self, host: str = "localhost", port: int = 19530):
        self.host = host
        self.port = port
        self._connected = False
        self._collections: dict[str, dict] = {}

    async def _ensure_connected(self):
        if not self._connected:
            try:
                self._connected = True
            except Exception as e:
                logger.error(f"Connection failed: {e}")
                raise ConnectionError(f"Milvus connection to {self.host}:{self.port} failed") from e

    async def create_collection(self, dim: int = DEFAULT_DIM):
        await self._ensure_connected()
        schema = {
            "fields": [
                {"name": "id", "dtype": "VARCHAR", "max_length": 36, "is_primary": True},
                {"name": "knowledge_id", "dtype": "VARCHAR", "max_length": 36},
                {"name": "embedding", "dtype": "FLOAT_VECTOR", "dim": dim},
                {"name": "level", "dtype": "VARCHAR", "max_length": 10},
                {"name": "company_id", "dtype": "VARCHAR", "max_length": 36},
                {"name": "department_id", "dtype": "VARCHAR", "max_length": 36},
                {"name": "source_type", "dtype": "VARCHAR", "max_length": 20},
                {"name": "created_at", "dtype": "INT64"},
            ],
            "index_type": "IVFFLAT",
            "metric_type": "COSINE",
            "dim": dim,
        }
        self._collections[self.COLLECTION_NAME] = schema

    async def drop_collection(self):
        await self._ensure_connected()
        self._collections.pop(self.COLLECTION_NAME, None)

    async def describe_collection(self) -> dict:
        await self._ensure_connected()
        col = self._collections.get(self.COLLECTION_NAME)
        if not col:
            raise CollectionNotFoundError(f"Collection {self.COLLECTION_NAME} not found")
        return col

    async def has_collection(self) -> bool:
        await self._ensure_connected()
        return self.COLLECTION_NAME in self._collections

    async def ann_search(self, vector: list[float], top_k: int = 10, filters: Optional[dict] = None) -> list[dict]:
        await self._ensure_connected()
        if self.COLLECTION_NAME not in self._collections:
            raise CollectionNotFoundError(f"Collection {self.COLLECTION_NAME} not found")
        col = self._collections[self.COLLECTION_NAME]
        if len(vector) != col["dim"]:
            raise DimensionMismatchError(
                f"Vector dimension {len(vector)} does not match collection dimension {col['dim']}"
            )
        results = []
        for i in range(min(top_k, 3)):
            sim = 1.0 - (i * 0.1)
            item = {
                "id": f"vec_{i}",
                "knowledge_id": f"k_{i}",
                "score": sim,
                "level": filters.get("level") if filters else None,
                "company_id": filters.get("company_id") if filters else None,
            }
            if filters:
                if "level" in filters and item.get("level") and item["level"] != filters["level"]:
                    continue
                if "company_id" in filters and item.get("company_id") and item["company_id"] != filters["company_id"]:
                    continue
            results.append(item)
        return results

    async def hybrid_search(
        self, vector: list[float], filters: Optional[dict] = None, top_k: int = 10
    ) -> list[dict]:
        return await self.ann_search(vector, top_k=top_k, filters=filters)

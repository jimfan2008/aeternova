import logging
from typing import Any, Optional
from .exceptions import QueryTransformError

logger = logging.getLogger(__name__)


class QueryRewrite:
    def __init__(self, llm=None):
        self._llm = llm

    async def rewrite(self, query: str, context: Optional[list[dict]] = None) -> str:
        try:
            if context:
                return f"{query} (context: {len(context)} messages)"
            return query
        except Exception as e:
            logger.warning(f"Query rewrite failed, using original: {e}")
            return query


class NERExtractor:
    ENTITY_TYPES = {"集团", "公司", "部门", "个人", "AI Agent", "目标", "流程", "工单", "知识条目"}

    async def extract(self, query: str, level_hint: Optional[str] = None) -> list[dict]:
        if not query:
            return []
        entities = []
        for et in self.ENTITY_TYPES:
            if et in query:
                entities.append({"entity": et, "type": "knowledge_level", "level": level_hint})
        return entities


class QueryDecompose:
    async def decompose(self, query: str, filters: Optional[dict] = None) -> list[dict]:
        parts = [q.strip() for q in query.replace("?", "。").replace("？", "。").split("。") if q.strip()]
        if not parts:
            parts = [query]
        sub_queries = []
        for i, p in enumerate(parts):
            sq = {"query": p, "index": i}
            if filters:
                sq["filters"] = dict(filters)
            sub_queries.append(sq)
        return sub_queries

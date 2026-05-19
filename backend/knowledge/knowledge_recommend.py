import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)


class KnowledgeRecommend:
    def __init__(self, hybrid_search=None):
        self._hybrid = hybrid_search

    async def recommend(self, task_context: dict, top_k: int = 5) -> list[dict]:
        try:
            query_text = task_context.get("description", "") or task_context.get("content", "")
            goal = task_context.get("goal")
            if goal:
                query_text = f"{query_text} {goal}"
            if not self._hybrid:
                return []
            results = await self._hybrid.dual_path_search(
                query_embedding=[0.0] * 1024,
                query_text=query_text,
                top_k=top_k,
            )
            for i, r in enumerate(results):
                r["recommend_score"] = r.get("fused_score", r.get("score", 0)) * (1.0 - i * 0.05)
            results.sort(key=lambda x: x.get("recommend_score", 0), reverse=True)
            return results
        except Exception as e:
            logger.warning(f"Recommendation failed: {e}")
            return []

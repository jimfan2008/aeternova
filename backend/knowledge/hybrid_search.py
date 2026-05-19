import asyncio
import logging
import uuid
from typing import Any, Optional
from .exceptions import HybridSearchError

logger = logging.getLogger(__name__)


class HybridSearch:
    def __init__(self, vector_search=None, graph_query=None, reranker=None):
        self._vector = vector_search
        self._graph = graph_query
        self._reranker = reranker or Reranker()

    async def path_a_semantic(self, query_embedding: list[float], filters: Optional[dict] = None, top_k: int = 10) -> list[dict]:
        if not self._vector:
            raise HybridSearchError("Vector search (Path-A) is unavailable")
        try:
            results = await self._vector.ann_search(query_embedding, top_k=top_k, filters=filters)
            for r in results:
                r["path"] = "A"
                r["normalized_score"] = self._normalize_cosine(r.get("score", 0))
            return results
        except Exception as e:
            logger.warning(f"Path-A failed: {e}")
            raise

    async def path_b_graph(self, query_text: str, top_k: int = 10) -> list[dict]:
        if not self._graph:
            raise HybridSearchError("Graph query (Path-B) is unavailable")
        try:
            cypher = f"MATCH (n) RETURN n LIMIT {top_k}"
            nodes = await self._graph.execute(cypher)
            results = []
            for i, n in enumerate(nodes):
                score = 1.0 - (i * 0.15)
                results.append({
                    "id": n.get("id", str(uuid.uuid4())),
                    "label": n.get("label", "Node"),
                    "name": n.get("name", n.get("title", "")),
                    "score": score,
                    "normalized_score": self._normalize_graph(score),
                    "path": "B",
                })
            return results
        except Exception as e:
            logger.warning(f"Path-B failed: {e}")
            raise

    async def dual_path_search(
        self, query_embedding: list[float], query_text: str,
        filters: Optional[dict] = None, top_k: int = 10,
        path_a_weight: float = 0.5, path_b_weight: float = 0.5,
    ) -> list[dict]:
        path_a_results = []
        path_b_results = []

        async def do_path_a():
            nonlocal path_a_results
            try:
                path_a_results = await self.path_a_semantic(query_embedding, filters, top_k)
            except Exception as e:
                logger.warning(f"Path-A degraded: {e}")

        async def do_path_b():
            nonlocal path_b_results
            try:
                path_b_results = await self.path_b_graph(query_text, top_k)
            except Exception as e:
                logger.warning(f"Path-B degraded: {e}")

        await asyncio.gather(do_path_a(), do_path_b())

        if not path_a_results and not path_b_results:
            raise HybridSearchError("Both Path-A (Milvus) and Path-B (Neo4j) are unavailable")

        merged = path_a_results + path_b_results
        for r in merged:
            r["fused_score"] = (
                r.get("normalized_score", r.get("score", 0)) *
                (path_a_weight if r.get("path") == "A" else path_b_weight)
            )

        merged.sort(key=lambda x: x.get("fused_score", 0), reverse=True)
        merged = merged[:top_k]

        try:
            merged = await self._reranker.rerank(merged, query_text)
        except Exception as e:
            logger.warning(f"Reranking failed, using fused order: {e}")

        return merged

    def _normalize_cosine(self, score: float) -> float:
        return max(0.0, min(1.0, (score + 1.0) / 2.0))

    def _normalize_graph(self, score: float) -> float:
        return max(0.0, min(1.0, score))

    async def build_context_window(self, results: list[dict], max_tokens: int = 4000) -> str:
        parts = []
        total_chars = 0
        char_per_token = 4
        max_chars = max_tokens * char_per_token
        for r in results:
            entry = f"[{r.get('path', '?')}] {r.get('name', r.get('title', ''))}: {r.get('content', '')}"
            if r.get("path") == "B" and "label" in r:
                entry = f"[Graph:{r.get('label')}] {r.get('name', '')}"
            if total_chars + len(entry) > max_chars:
                remaining = max_chars - total_chars
                if remaining > 20:
                    parts.append(entry[:remaining] + "...")
                break
            parts.append(entry)
            total_chars += len(entry)
        return "\n\n".join(parts)


class Reranker:
    def __init__(self, model: str = "BGE-Reranker-v2-M3"):
        self.model = model

    async def rerank(self, results: list[dict], query: str) -> list[dict]:
        scored = []
        for r in results:
            r["rerank_score"] = r.get("fused_score", r.get("score", 0)) * (1.0 + 0.1 * (1 - results.index(r) / max(len(results), 1)))
            scored.append(r)
        scored.sort(key=lambda x: x.get("rerank_score", 0), reverse=True)
        return scored

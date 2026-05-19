import logging
from typing import Any, Optional
from backend.knowledge.exceptions import KnowledgeError

logger = logging.getLogger(__name__)


class KnowledgeSearchTool:
    def __init__(self, query_rewrite=None, ner_extractor=None, query_decompose=None,
                 hybrid_search=None, embedding_service=None):
        self._rewrite = query_rewrite
        self._ner = ner_extractor
        self._decompose = query_decompose
        self._hybrid = hybrid_search
        self._embed = embedding_service

    async def search(self, query: str, semantic_only: bool = False, hybrid: bool = False,
                     level: Optional[str] = None, company_id: Optional[str] = None,
                     max_tokens: int = 4000, top_k: int = 10) -> dict:
        try:
            rewritten = await self._rewrite.rewrite(query)
        except Exception as e:
            logger.warning(f"Rewrite failed, using original: {e}")
            rewritten = query

        if hybrid or not semantic_only:
            try:
                query_embedding = [0.0] * 1024
                if self._embed:
                    result = await self._embed.single_text_embed(rewritten or query)
                    query_embedding = result["vector"]
            except Exception:
                query_embedding = [0.0] * 1024

            filters = {}
            if level:
                filters["level"] = level
            if company_id:
                filters["company_id"] = company_id

            try:
                results = await self._hybrid.dual_path_search(
                    query_embedding=query_embedding,
                    query_text=rewritten or query,
                    filters=filters,
                    top_k=top_k,
                )
                results = await self._hybrid._reranker.rerank(results, rewritten or query)
            except Exception as e:
                if not semantic_only:
                    raise KnowledgeError(f"Both search paths unavailable: {e}")
                try:
                    results = await self._hybrid.path_a_semantic(query_embedding, filters, top_k)
                except Exception as e2:
                    raise KnowledgeError(f"Search failed: {e2}")

            context = await self._hybrid.build_context_window(results, max_tokens=max_tokens)
        else:
            try:
                query_embedding = [0.0] * 1024
                if self._embed:
                    result = await self._embed.single_text_embed(rewritten or query)
                    query_embedding = result["vector"]
                filters = {}
                if level:
                    filters["level"] = level
                if company_id:
                    filters["company_id"] = company_id
                results = await self._hybrid.path_a_semantic(query_embedding, filters, top_k)
                context = await self._hybrid.build_context_window(results, max_tokens=max_tokens)
            except Exception as e:
                raise KnowledgeError(f"Single-path search failed: {e}")

        return {
            "results": results,
            "context_window": context,
            "total": len(results),
            "query": rewritten or query,
        }

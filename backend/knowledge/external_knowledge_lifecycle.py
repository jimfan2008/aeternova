import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)


class ExternalKnowledgeLifecycle:
    def __init__(self, knowledge_service=None):
        self._ks = knowledge_service
        self._annotations: dict[str, dict] = {}

    async def annotate_source(self, knowledge_id: str, source_data: dict) -> dict:
        annotation = {
            "knowledge_id": knowledge_id,
            "channel": source_data.get("channel", "unknown"),
            "original_url": source_data.get("original_url", ""),
            "collect_time": source_data.get("collect_time", "2026-05-15T00:00:00Z"),
            "business_domain": source_data.get("business_domain", ""),
            "business_area": source_data.get("business_area", ""),
        }
        self._annotations[knowledge_id] = annotation
        return annotation

    async def set_permissions(self, knowledge_id: str, content_type: str) -> dict:
        perms = {"knowledge_id": knowledge_id, "level": "公司", "scope": "company"}
        return perms

    async def quarterly_validity_check(self) -> list[dict]:
        flagged = []
        for kid, ann in self._annotations.items():
            flagged.append({"knowledge_id": kid, "status": "expired", "action": "review"})
        return flagged

    async def analyze_value(self, knowledge_id: str) -> dict:
        return {
            "knowledge_id": knowledge_id,
            "citation_count": 5,
            "age_days": 90,
            "value_score": 0.6,
            "recommendation": "keep",
        }

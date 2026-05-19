import logging
import uuid
from datetime import datetime, timedelta
from typing import Any, Optional

logger = logging.getLogger(__name__)


class KnowledgeLifecycle:
    def __init__(self, knowledge_service=None, notification_service=None):
        self._knowledge_service = knowledge_service
        self._notification_service = notification_service

    async def mark_unreferenced_for_elimination(self, cycle_days: int = 90) -> list[dict]:
        marked = []
        if self._knowledge_service:
            all_knowledge = await self._knowledge_service.get_all_knowledge()
            cutoff = datetime.utcnow() - timedelta(days=cycle_days)
            for item in all_knowledge:
                created = item.get("created_at", "")
                updated = item.get("updated_at", "")
                last_ref = item.get("last_referenced_at", created)
                ref_time = datetime.fromisoformat(last_ref) if isinstance(last_ref, str) else last_ref
                if ref_time < cutoff:
                    await self._knowledge_service.update_knowledge(item["id"], {"status": "待淘汰"})
                    marked.append({"id": item["id"], "title": item.get("title", ""), "status": "待淘汰"})
                    if self._notification_service:
                        await self._notification_service.notify(
                            recipient=item.get("creator", "level_owner"),
                            message=f"Knowledge '{item.get('title', '')}' marked for elimination due to no citations",
                        )
        return marked

    async def iterate_knowledge(self, knowledge_id: str, new_data: dict) -> dict:
        if self._knowledge_service:
            existing = await self._knowledge_service.get_knowledge(knowledge_id)
            if existing:
                current_version = float(existing.get("version", 1.0))
                new_data["version"] = current_version + 0.1
                updated = await self._knowledge_service.update_knowledge(knowledge_id, new_data)
                return updated
        return {"id": knowledge_id, "version": "1.0", "status": "updated"}

    async def mark_substandard_pending_review(self, knowledge_id: str, reason: str = "") -> dict:
        if self._knowledge_service:
            await self._knowledge_service.update_knowledge(knowledge_id, {"status": "pending_review", "review_reason": reason})
            item = await self._knowledge_service.get_knowledge(knowledge_id)
            if self._notification_service and item:
                await self._notification_service.notify(
                    recipient=item.get("creator", "responsible_person"),
                    message=f"Distilled knowledge pending review, please confirm acceptance",
                )
        return {"id": knowledge_id, "status": "pending_review", "reason": reason}

    async def get_pending_review_dialog_prompt(self, knowledge_id: str) -> str:
        return "Distilled knowledge pending review, please confirm acceptance"

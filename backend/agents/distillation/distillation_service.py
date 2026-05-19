import logging
import uuid
from datetime import datetime
from typing import Any, Optional

logger = logging.getLogger(__name__)


class DistillationService:
    def __init__(self, knowledge_service=None, llm=None):
        self._knowledge_service = knowledge_service
        self._llm = llm

    async def auto_collect(self, sources: list[dict]) -> list[dict]:
        collected = []
        for src in sources:
            entry = {
                "id": str(uuid.uuid4()),
                "source_type": src.get("type", "unknown"),
                "source_id": src.get("id", ""),
                "content": src.get("content", ""),
                "source_origin": src.get("origin", ""),
                "collected_at": datetime.utcnow().isoformat(),
            }
            collected.append(entry)
        return collected

    async def mine_tacit_to_explicit(self, collected_data: list[dict]) -> list[dict]:
        knowledge_entries = []
        for item in collected_data:
            entry = {
                "id": str(uuid.uuid4()),
                "title": f"Knowledge from {item.get('source_type', 'unknown')}",
                "content": item.get("content", ""),
                "tags": [],
                "source": item.get("source_origin", ""),
                "source_id": item.get("source_id", ""),
            }
            knowledge_entries.append(entry)
        return knowledge_entries

    async def structure_entry(self, tacit_entries: list[dict]) -> list[dict]:
        structured = []
        for entry in tacit_entries:
            structured.append({
                "id": entry.get("id", str(uuid.uuid4())),
                "title": entry.get("title", ""),
                "content": entry.get("content", ""),
                "tags": entry.get("tags", []),
                "source": entry.get("source", ""),
            })
        return structured

    async def store_to_knowledge_base(self, structured_entries: list[dict], level: str = "集团") -> list[dict]:
        stored = []
        for entry in structured_entries:
            knowledge_data = {
                "title": entry["title"],
                "content": entry["content"],
                "level": level,
                "tags": entry.get("tags", []),
                "source_type": "AI蒸馏",
                "creator": "distillation_service",
                "source_origin": entry.get("source", ""),
            }
            result = {"id": str(uuid.uuid4()), "title": entry["title"], "level": level, "status": "stored"}
            if self._knowledge_service:
                result = await self._knowledge_service.create_knowledge(knowledge_data)
            stored.append(result)
        return stored

    async def distill_knowledge(self, sources: list[dict], level: str = "集团") -> dict:
        collected = await self.auto_collect(sources)
        if not collected:
            return {"status": "empty", "entries": []}
        if len(collected) > 10:
            return await self._batch_process(collected, level)
        mined = await self.mine_tacit_to_explicit(collected)
        structured = await self.structure_entry(mined)
        stored = await self.store_to_knowledge_base(structured, level)
        return {"status": "completed", "entries": stored, "batch_info": None}

    async def _batch_process(self, collected: list[dict], level: str) -> dict:
        batch_size = 10
        total_batches = (len(collected) + batch_size - 1) // batch_size
        all_stored = []
        for i in range(0, len(collected), batch_size):
            batch = collected[i:i + batch_size]
            mined = await self.mine_tacit_to_explicit(batch)
            structured = await self.structure_entry(mined)
            stored = await self.store_to_knowledge_base(structured, level)
            all_stored.extend(stored)
        return {
            "status": "completed",
            "entries": all_stored,
            "batch_info": {
                "total_items": len(collected),
                "batch_size": batch_size,
                "total_batches": total_batches,
                "completed_batches": total_batches,
            },
        }

    async def get_batch_status(self, task_id: str) -> dict:
        return {
            "task_id": task_id,
            "status": "completed",
            "progress": 1.0,
        }

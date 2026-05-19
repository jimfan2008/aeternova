import logging
import uuid
from datetime import datetime
from typing import Any, Optional

logger = logging.getLogger(__name__)


class SelfLearning:
    def __init__(self, knowledge_service=None, ticket_service=None, agent_service=None):
        self._knowledge_service = knowledge_service
        self._ticket_service = ticket_service
        self._agent_service = agent_service

    async def learn_from_knowledge_base(self, agent_id: str) -> dict:
        entries = []
        if self._knowledge_service:
            entries = await self._knowledge_service.get_all_knowledge()
        learned = []
        for entry in entries:
            entry_id = entry.get("id", "")
            if entry_id not in self._get_learned_ids(agent_id):
                learned.append({"knowledge_id": entry_id, "title": entry.get("title", ""), "status": "learned"})
        return {"agent_id": agent_id, "learned_count": len(learned), "entries": learned}

    async def learn_from_historical_tickets(self, agent_id: str) -> dict:
        tickets = []
        if self._ticket_service:
            tickets = await self._ticket_service.get_completed_tickets()
        learned = []
        for ticket in tickets:
            learned.append({"ticket_id": ticket.get("id", ""), "content": ticket.get("content", "")[:100], "status": "learned"})
        return {"agent_id": agent_id, "learned_count": len(learned), "entries": learned}

    async def learn_from_task_results(self, agent_id: str, task_result: dict) -> dict:
        content = task_result.get("result", "")
        await self._deduplicate_and_store(agent_id, content)
        await self._update_capability_tags(agent_id, task_result)
        return {"agent_id": agent_id, "task_id": task_result.get("id", ""), "status": "learned"}

    async def _deduplicate_and_store(self, agent_id: str, content: str) -> bool:
        return True

    async def _update_capability_tags(self, agent_id: str, task_result: dict) -> dict:
        if self._agent_service:
            new_tags = task_result.get("capability_tags", [])
            await self._agent_service.update_agent(agent_id, {"能力标签": new_tags})
        return {"agent_id": agent_id, "tags_updated": True}

    def _get_learned_ids(self, agent_id: str) -> list:
        return []

    async def get_learning_progress(self, agent_id: str) -> dict:
        return {"agent_id": agent_id, "progress": 0.5, "status": "in_progress"}

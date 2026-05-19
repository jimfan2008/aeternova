import logging
import uuid
from datetime import datetime
from typing import Any, Optional

logger = logging.getLogger(__name__)


class SkillTransform:
    def __init__(self, tool_registry=None, process_service=None):
        self._tool_registry = tool_registry
        self._process_service = process_service

    async def knowledge_to_skill(self, knowledge_entry: dict) -> dict:
        skill = {
            "id": str(uuid.uuid4()),
            "name": f"skill_{knowledge_entry.get('title', 'untitled').replace(' ', '_')}",
            "version": "1.0",
            "knowledge_id": knowledge_entry.get("id", ""),
            "description": knowledge_entry.get("content", "")[:200],
            "created_at": datetime.utcnow().isoformat(),
            "status": "active",
        }
        return skill

    async def auto_connect_to_process(self, skill: dict) -> dict:
        process_nodes = []
        if self._process_service:
            process_nodes = await self._process_service.get_all_process_nodes()
        connections = []
        for node in process_nodes:
            if skill.get("name", "").lower() in node.get("name", "").lower() or node.get("name", "").lower() in skill.get("name", "").lower():
                connections.append({"skill_id": skill["id"], "process_node_id": node.get("id", ""), "status": "connected"})
        if not connections:
            connections.append({"skill_id": skill["id"], "process_node_id": "", "status": "pending"})
        skill["process_connections"] = connections
        return skill

    async def register_as_tool(self, skill: dict) -> dict:
        if self._tool_registry:
            await self._tool_registry.register_tool(
                name=skill["name"],
                description=skill.get("description", ""),
                func=self._create_skill_func(skill),
            )
        skill["tool_registered"] = True
        return skill

    async def transform_and_register(self, knowledge_entry: dict) -> list[dict]:
        skills = await self.knowledge_to_skill(knowledge_entry)
        connected = await self.auto_connect_to_process(skills)
        registered = await self.register_as_tool(connected)
        return [registered]

    async def transform_multiple(self, knowledge_entries: list[dict]) -> list[dict]:
        all_skills = []
        for entry in knowledge_entries:
            skills = await self.transform_and_register(entry)
            all_skills.extend(skills)
        return all_skills

    def _create_skill_func(self, skill: dict):
        async def skill_func(**kwargs):
            return {"skill": skill["name"], "result": "executed", "params": kwargs}
        return skill_func

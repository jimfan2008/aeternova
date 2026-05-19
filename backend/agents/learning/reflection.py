import logging
import uuid
from datetime import datetime
from typing import Any, Optional

logger = logging.getLogger(__name__)


class Reflection:
    def __init__(self, skill_transform=None, ticket_service=None):
        self._skill_transform = skill_transform
        self._ticket_service = ticket_service

    async def reflect_after_task(self, task_result: dict) -> dict:
        report_id = str(uuid.uuid4())
        is_success = task_result.get("status") == "success"
        if is_success:
            return await self._success_reflection(report_id, task_result)
        return await self._failure_reflection(report_id, task_result)

    async def _success_reflection(self, report_id: str, task_result: dict) -> dict:
        skill = None
        if self._skill_transform:
            knowledge_entry = {"id": task_result.get("id", ""), "title": task_result.get("name", ""), "content": task_result.get("result", "")}
            skill = await self._skill_transform.knowledge_to_skill(knowledge_entry)
        report = {
            "id": report_id,
            "ticket_id": task_result.get("ticket_id", ""),
            "type": "success",
            "execution_process": task_result.get("execution_process", ""),
            "issues_encountered": task_result.get("issues", []),
            "improvement_suggestions": task_result.get("improvements", []),
            "best_practice_skill": skill,
            "created_at": datetime.utcnow().isoformat(),
        }
        if report["ticket_id"] and self._ticket_service:
            await self._ticket_service.update_ticket(report["ticket_id"], {"reflection_id": report_id})
        return report

    async def _failure_reflection(self, report_id: str, task_result: dict) -> dict:
        report = {
            "id": report_id,
            "ticket_id": task_result.get("ticket_id", ""),
            "type": "failure",
            "execution_process": task_result.get("execution_process", ""),
            "issues_encountered": task_result.get("issues", []),
            "root_cause_analysis": task_result.get("root_cause", "Unknown"),
            "improvement_suggestions": task_result.get("improvements", []),
            "created_at": datetime.utcnow().isoformat(),
        }
        skill = task_result.get("existing_skill")
        if skill and self._skill_transform:
            skill["version"] = str(float(skill.get("version", "1.0")) + 0.1)
            report["improved_skill"] = skill
        if report["ticket_id"] and self._ticket_service:
            await self._ticket_service.update_ticket(report["ticket_id"], {"reflection_id": report_id})
        return report

    async def generate_reflection_report(self, task_result: dict) -> dict:
        return await self.reflect_after_task(task_result)

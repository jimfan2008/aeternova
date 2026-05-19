import logging
from typing import Any, Optional
from .exceptions import VersionNotFoundError

logger = logging.getLogger(__name__)


class SystemKnowledgeVersion:
    def __init__(self):
        self._versions: dict[str, list[dict]] = {}

    async def init_version(self, knowledge_id: str, data: dict) -> dict:
        v = {
            "knowledge_id": knowledge_id,
            "version": 1,
            "data": dict(data),
            "change_reason": data.get("change_reason", ""),
            "changed_by": data.get("changed_by", ""),
            "changed_via_ticket": data.get("changed_via_ticket", ""),
            "depends_on": data.get("depends_on", []),
            "created_at": "2026-05-15T00:00:00Z",
        }
        self._versions[knowledge_id] = [v]
        return v

    async def increment_version(self, knowledge_id: str, data: dict) -> dict:
        history = self._versions.setdefault(knowledge_id, [])
        current_v = history[0]["version"] if history else 0
        new_v = current_v + 1
        entry = {
            "knowledge_id": knowledge_id,
            "version": new_v,
            "data": dict(data),
            "change_reason": data.get("change_reason", ""),
            "changed_by": data.get("changed_by", ""),
            "changed_via_ticket": data.get("changed_via_ticket", ""),
            "depends_on": data.get("depends_on", []),
            "created_at": "2026-05-15T00:00:00Z",
        }
        history.insert(0, entry)
        return entry

    async def get_version_history(self, knowledge_id: str) -> list[dict]:
        return self._versions.get(knowledge_id, [])

    async def get_version(self, knowledge_id: str, version: int) -> dict:
        history = self._versions.get(knowledge_id, [])
        for v in history:
            if v["version"] == version:
                return v
        raise VersionNotFoundError(f"Version {version} not found for knowledge {knowledge_id}")

    async def dependency_cascade_analysis(self, knowledge_id: str) -> list[dict]:
        history = self._versions.get(knowledge_id, [])
        if not history:
            return []
        current = history[0]
        dependents = []
        for dep_id in current.get("depends_on", []):
            dep_history = self._versions.get(dep_id, [])
            if dep_history:
                dependents.append({"id": dep_id, "version": dep_history[0]["version"], "affected": True})
        return dependents

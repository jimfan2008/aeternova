import logging
from typing import Any, Optional
from .exceptions import VersionConflictError, VersionNotFoundError

logger = logging.getLogger(__name__)


class KnowledgeVersion:
    def __init__(self):
        self._versions: dict[str, list[dict]] = {}
        self._locks: dict[str, int] = {}

    async def init_version(self, knowledge_id: str, data: dict) -> dict:
        v = {
            "knowledge_id": knowledge_id,
            "version": "1.0",
            "data": dict(data),
            "created_at": "2026-05-15T00:00:00Z",
        }
        self._versions[knowledge_id] = [v]
        self._locks[knowledge_id] = 0
        return v

    async def increment_version(self, knowledge_id: str, data: dict, expected_version: Optional[str] = None) -> dict:
        if knowledge_id not in self._versions:
            raise VersionNotFoundError(f"No versions for knowledge {knowledge_id}")
        history = self._versions[knowledge_id]
        current = history[0]
        if expected_version and current["version"] != expected_version:
            raise VersionConflictError(
                f"Version conflict: expected {expected_version}, current {current['version']}"
            )
        current_v = float(current["version"])
        new_v = f"{int(current_v) + 1}.0"
        entry = {
            "knowledge_id": knowledge_id,
            "version": new_v,
            "data": dict(data),
            "created_at": "2026-05-15T00:00:00Z",
        }
        history.insert(0, entry)
        return entry

    async def get_version_history(self, knowledge_id: str) -> list[dict]:
        return self._versions.get(knowledge_id, [])

    async def get_version(self, knowledge_id: str, version: str) -> dict:
        history = self._versions.get(knowledge_id, [])
        for v in history:
            if v["version"] == version:
                return v
        raise VersionNotFoundError(f"Version {version} not found for knowledge {knowledge_id}")

    async def version_diff(self, knowledge_id: str, v1: str, v2: str) -> dict:
        ver1 = await self.get_version(knowledge_id, v1)
        ver2 = await self.get_version(knowledge_id, v2)
        d1 = ver1.get("data", {})
        d2 = ver2.get("data", {})
        diff = {}
        all_keys = set(d1.keys()) | set(d2.keys())
        for k in all_keys:
            if d1.get(k) != d2.get(k):
                diff[k] = {"from": d1.get(k), "to": d2.get(k)}
        return diff

    async def rollback(self, knowledge_id: str, target_version: str) -> dict:
        target = await self.get_version(knowledge_id, target_version)
        return await self.increment_version(knowledge_id, target["data"])

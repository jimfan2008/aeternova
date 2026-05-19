import json
import time
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class EpisodicMemory:
    def __init__(self, mongo_client=None, db_name: str = "aeternova"):
        self._client = mongo_client
        self._db_name = db_name
        self._local_store: list[dict] = []

    def _collection(self):
        if self._client:
            return self._client[self._db_name]["episodic_memory"]
        return None

    async def store_episode(self, agent_id: str, episode: dict) -> str:
        episode_id = f"ep-{agent_id}-{int(time.time() * 1000)}"
        record = {
            "_id": episode_id,
            "agent_id": agent_id,
            "task_type": episode.get("task_type", "general"),
            "task_id": episode.get("task_id", ""),
            "input": episode.get("input", {}),
            "actions": episode.get("actions", []),
            "output": episode.get("output", {}),
            "success": episode.get("success", True),
            "duration_ms": episode.get("duration_ms", 0),
            "reflection": episode.get("reflection", ""),
            "timestamp": time.time(),
        }

        collection = self._collection()
        if collection is not None:
            await collection.insert_one(record)
        else:
            self._local_store.append(record)

        return episode_id

    async def query_by_task_type(self, agent_id: str, task_type: str, limit: int = 20) -> list[dict]:
        collection = self._collection()
        if collection is not None:
            cursor = collection.find(
                {"agent_id": agent_id, "task_type": task_type},
            ).sort("timestamp", -1).limit(limit)
            return await cursor.to_list(length=limit)

        results = [
            m for m in self._local_store
            if m["agent_id"] == agent_id and m["task_type"] == task_type
        ]
        results.sort(key=lambda x: x["timestamp"], reverse=True)
        return results[:limit]

    async def query_by_task_id(self, task_id: str) -> Optional[dict]:
        collection = self._collection()
        if collection is not None:
            return await collection.find_one({"task_id": task_id})

        for m in self._local_store:
            if m["task_id"] == task_id:
                return m
        return None

    async def query_recent(self, agent_id: str, limit: int = 20) -> list[dict]:
        collection = self._collection()
        if collection is not None:
            cursor = collection.find(
                {"agent_id": agent_id},
            ).sort("timestamp", -1).limit(limit)
            return await cursor.to_list(length=limit)

        results = [m for m in self._local_store if m["agent_id"] == agent_id]
        results.sort(key=lambda x: x["timestamp"], reverse=True)
        return results[:limit]

    async def query_by_success(self, agent_id: str, success: bool, limit: int = 20) -> list[dict]:
        collection = self._collection()
        if collection is not None:
            cursor = collection.find(
                {"agent_id": agent_id, "success": success},
            ).sort("timestamp", -1).limit(limit)
            return await cursor.to_list(length=limit)

        results = [
            m for m in self._local_store
            if m["agent_id"] == agent_id and m["success"] == success
        ]
        results.sort(key=lambda x: x["timestamp"], reverse=True)
        return results[:limit]

    async def delete_episode(self, episode_id: str):
        collection = self._collection()
        if collection is not None:
            await collection.delete_one({"_id": episode_id})
        else:
            self._local_store = [m for m in self._local_store if m["_id"] != episode_id]

    async def get_statistics(self, agent_id: str) -> dict:
        collection = self._collection()
        if collection is not None:
            total = await collection.count_documents({"agent_id": agent_id})
            success = await collection.count_documents({"agent_id": agent_id, "success": True})
            task_types = await collection.distinct("task_type", {"agent_id": agent_id})
            return {"total": total, "success": success, "failed": total - success, "task_types": task_types}

        episodes = [m for m in self._local_store if m["agent_id"] == agent_id]
        task_types = list(set(m["task_type"] for m in episodes))
        return {
            "total": len(episodes),
            "success": sum(1 for m in episodes if m["success"]),
            "failed": sum(1 for m in episodes if not m["success"]),
            "task_types": task_types,
        }

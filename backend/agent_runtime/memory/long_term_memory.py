import json
import time
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class LongTermMemory:
    def __init__(self, db_pool=None):
        self._pool = db_pool
        self._local_store: list[dict] = []

    async def store(self, agent_id: str, memory_item: dict) -> str:
        memory_id = f"ltm-{agent_id}-{int(time.time() * 1000)}"
        record = {
            "id": memory_id,
            "agent_id": agent_id,
            "type": memory_item.get("type", "experience"),
            "content": memory_item.get("content", ""),
            "tags": memory_item.get("tags", []),
            "source": memory_item.get("source", ""),
            "importance": memory_item.get("importance", 0.5),
            "timestamp": time.time(),
        }

        if self._pool:
            await self._pool.execute(
                "INSERT INTO long_term_memory (id, agent_id, type, content, tags, source, importance, timestamp) "
                "VALUES ($1, $2, $3, $4, $5, $6, $7, $8)",
                record["id"], record["agent_id"], record["type"], record["content"],
                json.dumps(record["tags"]), record["source"], record["importance"], record["timestamp"],
            )
        else:
            self._local_store.append(record)

        return memory_id

    async def search(self, agent_id: str, query: str, limit: int = 10) -> list[dict]:
        if self._pool:
            rows = await self._pool.fetch(
                "SELECT * FROM long_term_memory WHERE agent_id = $1 AND content ILIKE $2 "
                "ORDER BY importance DESC, timestamp DESC LIMIT $3",
                agent_id, f"%{query}%", limit,
            )
            return [dict(r) for r in rows]

        results = [
            m for m in self._local_store
            if m["agent_id"] == agent_id and (query.lower() in m["content"].lower() or query.lower() in " ".join(m["tags"]))
        ]
        results.sort(key=lambda x: (x["importance"], x["timestamp"]), reverse=True)
        return results[:limit]

    async def get_by_id(self, memory_id: str) -> Optional[dict]:
        if self._pool:
            row = await self._pool.fetchrow("SELECT * FROM long_term_memory WHERE id = $1", memory_id)
            return dict(row) if row else None

        for m in self._local_store:
            if m["id"] == memory_id:
                return m
        return None

    async def update_importance(self, memory_id: str, importance: float):
        if self._pool:
            await self._pool.execute(
                "UPDATE long_term_memory SET importance = $1 WHERE id = $2",
                importance, memory_id,
            )
        else:
            for m in self._local_store:
                if m["id"] == memory_id:
                    m["importance"] = importance
                    break

    async def delete(self, memory_id: str):
        if self._pool:
            await self._pool.execute("DELETE FROM long_term_memory WHERE id = $1", memory_id)
        else:
            self._local_store = [m for m in self._local_store if m["id"] != memory_id]

    async def get_all(self, agent_id: str, limit: int = 100, offset: int = 0) -> list[dict]:
        if self._pool:
            rows = await self._pool.fetch(
                "SELECT * FROM long_term_memory WHERE agent_id = $1 "
                "ORDER BY timestamp DESC LIMIT $2 OFFSET $3",
                agent_id, limit, offset,
            )
            return [dict(r) for r in rows]

        results = [m for m in self._local_store if m["agent_id"] == agent_id]
        results.sort(key=lambda x: x["timestamp"], reverse=True)
        return results[offset:offset + limit]

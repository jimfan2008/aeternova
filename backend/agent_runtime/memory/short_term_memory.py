import json
import time
import logging
from typing import Optional

logger = logging.getLogger(__name__)

DEFAULT_TTL = 3600
MAX_CONTEXT_WINDOW = 50


class ShortTermMemory:
    def __init__(self, redis_client=None, ttl: int = DEFAULT_TTL, max_window: int = MAX_CONTEXT_WINDOW):
        self._redis = redis_client
        self._ttl = ttl
        self._max_window = max_window
        self._local_cache: dict[str, list[dict]] = {}

    def _session_key(self, agent_id: str, session_id: str) -> str:
        return f"memory:short:{agent_id}:{session_id}"

    async def store(self, agent_id: str, session_id: str, item: dict):
        item["timestamp"] = item.get("timestamp", time.time())
        key = self._session_key(agent_id, session_id)

        if self._redis:
            raw = await self._redis.get(key)
            messages = json.loads(raw) if raw else []
        else:
            messages = self._local_cache.get(key, [])

        messages.append(item)

        if len(messages) > self._max_window:
            messages = messages[-self._max_window:]

        raw = json.dumps(messages, ensure_ascii=False, default=str)
        if self._redis:
            await self._redis.setex(key, self._ttl, raw)
        else:
            self._local_cache[key] = messages

    async def get_context(self, agent_id: str, session_id: str, limit: int = 20) -> list[dict]:
        key = self._session_key(agent_id, session_id)

        if self._redis:
            raw = await self._redis.get(key)
            messages = json.loads(raw) if raw else []
        else:
            messages = self._local_cache.get(key, [])

        return messages[-limit:]

    async def clear(self, agent_id: str, session_id: str):
        key = self._session_key(agent_id, session_id)
        if self._redis:
            await self._redis.delete(key)
        self._local_cache.pop(key, None)

    async def clear_all(self, agent_id: str):
        if not self._redis:
            self._local_cache = {k: v for k, v in self._local_cache.items() if not k.startswith(f"memory:short:{agent_id}:")}
            return

        pattern = f"memory:short:{agent_id}:*"
        cursor = 0
        while True:
            cursor, keys = await self._redis.scan(cursor=cursor, match=pattern, count=100)
            if keys:
                await self._redis.delete(*keys)
            if cursor == 0:
                break

    async def summarize(self, agent_id: str, session_id: str) -> str:
        messages = await self.get_context(agent_id, session_id, limit=self._max_window)
        if not messages:
            return ""

        char_count = sum(len(m.get("content", "")) for m in messages)
        if char_count < 2000:
            return "\n".join(f"{m.get('role', '')}: {m.get('content', '')}" for m in messages)

        return f"[对话摘要] 共{len(messages)}条消息，约{char_count}字符"

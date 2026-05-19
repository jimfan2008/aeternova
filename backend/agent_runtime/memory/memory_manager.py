import json
import time
import logging
from typing import Any

logger = logging.getLogger(__name__)

DEFAULT_SHORT_TERM_WINDOW = 10
LTM_MAX_AGE_DAYS = 30
LTM_CLEANUP_INTERVAL = 86400


class MemoryManager:
    def __init__(self, short_term=None, long_term=None, episodic=None):
        self._short = short_term
        self._long = long_term
        self._episodic = episodic
        self._local_short: dict[str, list[dict]] = {}
        self._local_long: dict[str, list[dict]] = {}
        self._last_cleanup = time.time()

    def _session_key(self, agent_id: str, session_id: str) -> str:
        return f"{agent_id}:{session_id}"

    async def store_short_term(self, agent_id: str, session_id: str, item: dict, max_window: int = DEFAULT_SHORT_TERM_WINDOW):
        if self._short:
            await self._short.store(agent_id, session_id, item)
            return
        key = self._session_key(agent_id, session_id)
        msgs = self._local_short.setdefault(key, [])
        msgs.append({**item, "timestamp": time.time()})
        if len(msgs) > max_window:
            self._local_short[key] = msgs[-max_window:]

    async def get_short_term(self, agent_id: str, session_id: str, limit: int = DEFAULT_SHORT_TERM_WINDOW) -> list[dict]:
        if self._short:
            return await self._short.get_context(agent_id, session_id, limit)
        key = self._session_key(agent_id, session_id)
        return self._local_short.get(key, [])[-limit:]

    async def store_long_term(self, agent_id: str, content: str, tags: list[str] | None = None, importance: float = 0.5):
        tags = tags or []
        if self._long:
            await self._long.store(agent_id, {"content": content, "tags": tags, "type": "experience", "importance": importance, "source": "agent"})
            return
        mems = self._local_long.setdefault(agent_id, [])
        mems.append({"id": f"ltm-{agent_id}-{int(time.time()*1000)}", "agent_id": agent_id, "content": content, "tags": tags, "importance": importance, "timestamp": time.time()})

    async def search_long_term(self, agent_id: str, query: str, limit: int = 10) -> list[dict]:
        if self._long:
            return await self._long.search(agent_id, query, limit)
        mems = self._local_long.get(agent_id, [])
        q = query.lower()
        scored = []
        for m in mems:
            score = 0
            if q in m.get("content", "").lower():
                score += 1
            if any(q in t.lower() for t in m.get("tags", [])):
                score += 0.5
            if score > 0:
                scored.append((m, score + m.get("importance", 0)))
        scored.sort(key=lambda x: x[1], reverse=True)
        return [m for m, _ in scored[:limit]]

    async def store_episode(self, agent_id: str, episode: dict):
        if self._episodic:
            await self._episodic.store_episode(agent_id, episode)

    async def retrieve_relevant(self, agent_id: str, query: str, session_id: str = "") -> dict:
        short_term = await self.get_short_term(agent_id, session_id)
        long_term = await self.search_long_term(agent_id, query)
        return {"short_term": short_term, "long_term": long_term, "short_term_count": len(short_term), "long_term_count": len(long_term)}

    async def clear_agent(self, agent_id: str):
        if self._short:
            await self._short.clear_all(agent_id)
        self._local_short = {k: v for k, v in self._local_short.items() if not k.startswith(f"{agent_id}:")}
        self._local_long.pop(agent_id, None)
        logger.info("Memory cleared for agent: %s", agent_id)

    async def clear_session(self, agent_id: str, session_id: str):
        if self._short:
            await self._short.clear(agent_id, session_id)
        self._local_short.pop(self._session_key(agent_id, session_id), None)

    async def cleanup_expired(self, force: bool = False):
        now = time.time()
        if not force and now - self._last_cleanup < LTM_CLEANUP_INTERVAL:
            return
        cutoff = now - LTM_MAX_AGE_DAYS * 86400
        for agent_id in list(self._local_long.keys()):
            before = len(self._local_long[agent_id])
            self._local_long[agent_id] = [m for m in self._local_long[agent_id] if m.get("timestamp", 0) > cutoff]
            after = len(self._local_long[agent_id])
            if before != after:
                logger.info("Memory cleanup for agent %s: %d -> %d entries", agent_id, before, after)
        self._last_cleanup = now

    def get_stats(self, agent_id: str) -> dict:
        short_count = sum(1 for k, v in self._local_short.items() if k.startswith(f"{agent_id}:"))
        long_count = len(self._local_long.get(agent_id, []))
        long_size = sum(len(m.get("content", "")) for m in self._local_long.get(agent_id, []))
        return {"short_term_sessions": short_count, "long_term_entries": long_count, "long_term_size_bytes": long_size}

    def compress_long_term(self, agent_id: str) -> int:
        mems = self._local_long.get(agent_id, [])
        if not mems:
            return 0
        seen = set()
        deduped = []
        for m in sorted(mems, key=lambda x: x.get("importance", 0), reverse=True):
            key = m.get("content", "")[:100]
            if key not in seen:
                seen.add(key)
                deduped.append(m)
        before = len(mems)
        self._local_long[agent_id] = deduped[:200]
        after = len(self._local_long[agent_id])
        logger.info("Memory compression for agent %s: %d -> %d (%.0f%%)", agent_id, before, after, (1 - after / before) * 100 if before else 0)
        return before - after

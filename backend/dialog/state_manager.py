import json
import time
from typing import TypedDict, Optional

import redis.asyncio as aioredis


class DialogMessage(TypedDict, total=False):
    role: str
    content: str
    attachments: list[dict]
    timestamp: float


class DialogContext(TypedDict, total=False):
    company_id: str
    agent_id: Optional[str]
    pending_approval: Optional[str]
    active_subgraph: Optional[str]


class DialogState(TypedDict, total=False):
    dialog_id: str
    user_id: str
    channel: str
    master_state: Optional[dict]
    current_run_id: Optional[str]
    messages: list[DialogMessage]
    context: DialogContext
    created_at: float
    updated_at: float
    version: int


STATE_TTL = 86400
VERSION_CONFLICT_RETRIES = 3


class ConcurrentUpdateError(Exception):
    pass


class DialogStateManager:
    def __init__(self, redis_client: aioredis.Redis, ttl: int = STATE_TTL):
        self._redis = redis_client
        self._ttl = ttl

    def _state_key(self, dialog_id: str) -> str:
        return f"dialog:state:{dialog_id}"

    def _version_key(self, dialog_id: str) -> str:
        return f"dialog:version:{dialog_id}"

    async def create_state(self, state: DialogState) -> DialogState:
        dialog_id = state.get("dialog_id", "")
        now = time.time()
        state.setdefault("created_at", now)
        state["updated_at"] = now
        state["version"] = 1

        key = self._state_key(dialog_id)
        raw = json.dumps(state, ensure_ascii=False, default=str)
        await self._redis.setex(key, self._ttl, raw)
        return state

    async def get_state(self, dialog_id: str) -> Optional[DialogState]:
        key = self._state_key(dialog_id)
        raw = await self._redis.get(key)
        if raw is None:
            return None
        return json.loads(raw)

    async def update_state(self, dialog_id: str, updates: dict) -> DialogState:
        for attempt in range(VERSION_CONFLICT_RETRIES):
            state = await self.get_state(dialog_id)
            if state is None:
                raise ValueError(f"Dialog state not found: {dialog_id}")

            expected_version = state.get("version", 0)

            pipe = self._redis.pipeline()
            pipe.watch(self._version_key(dialog_id))
            current_version_raw = await pipe.get(self._version_key(dialog_id))

            if current_version_raw is not None:
                current_version = int(current_version_raw)
                if current_version != expected_version:
                    if attempt < VERSION_CONFLICT_RETRIES - 1:
                        continue
                    raise ConcurrentUpdateError(f"版本冲突: dialog_id={dialog_id}, expected={expected_version}, actual={current_version}")

            pipe.multi()
            state.update(updates)
            state["version"] = expected_version + 1
            state["updated_at"] = time.time()

            key = self._state_key(dialog_id)
            raw = json.dumps(state, ensure_ascii=False, default=str)
            pipe.setex(key, self._ttl, raw)
            pipe.set(self._version_key(dialog_id), state["version"])
            await pipe.execute()
            return state

        raise ConcurrentUpdateError(f"更新失败, 已达到最大重试次数: dialog_id={dialog_id}")

    async def delete_state(self, dialog_id: str):
        key = self._state_key(dialog_id)
        await self._redis.delete(key)
        await self._redis.delete(self._version_key(dialog_id))

    async def clear_state(self, dialog_id: str):
        await self.delete_state(dialog_id)

    async def append_message(self, dialog_id: str, message: DialogMessage):
        state = await self.get_state(dialog_id)
        if state is None:
            state = DialogState(
                dialog_id=dialog_id,
                user_id="",
                channel="",
                messages=[],
                context=DialogContext(),
                created_at=time.time(),
                updated_at=time.time(),
                version=1,
            )
        messages = state.get("messages", [])
        messages.append(message)
        await self.update_state(dialog_id, {"messages": messages, "updated_at": time.time()})

    async def set_context(self, dialog_id: str, context: DialogContext):
        await self.update_state(dialog_id, {"context": context, "updated_at": time.time()})

    async def set_master_state(self, dialog_id: str, master_state: dict):
        await self.update_state(dialog_id, {"master_state": master_state, "updated_at": time.time()})

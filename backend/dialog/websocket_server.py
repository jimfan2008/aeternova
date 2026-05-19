import json
import asyncio
import logging
from typing import Callable, Awaitable
from enum import Enum

import httpx

from dialog.state_manager import DialogStateManager
from dialog.file_handler import FileHandler

logger = logging.getLogger(__name__)

DEFAULT_MAX_MESSAGE_SIZE = 1024 * 1024 * 10
HEARTBEAT_INTERVAL = 30


class ConnectionState(Enum):
    CONNECTING = "connecting"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"


class WebSocketConnection:
    def __init__(self, session_id: str, websocket_send: Callable[[str], Awaitable[None]]):
        self.session_id = session_id
        self.state = ConnectionState.CONNECTING
        self._send = websocket_send
        self._heartbeat_task: asyncio.Task | None = None
        self._last_pong: float = 0.0

    async def send_message(self, message: str):
        if self.state != ConnectionState.DISCONNECTED:
            await self._send(message)

    async def send_json(self, data: dict):
        await self.send_message(json.dumps(data, ensure_ascii=False))

    async def close(self):
        self.state = ConnectionState.DISCONNECTED
        if self._heartbeat_task and not self._heartbeat_task.done():
            self._heartbeat_task.cancel()

    async def start_heartbeat(self):
        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())

    async def _heartbeat_loop(self):
        while self.state == ConnectionState.CONNECTED:
            try:
                await self.send_json({"type": "ping"})
                await asyncio.sleep(HEARTBEAT_INTERVAL)
            except Exception:
                break

    def handle_pong(self):
        self._last_pong = asyncio.get_event_loop().time()


class WebSocketServer:
    def __init__(
        self,
        state_manager: DialogStateManager,
        file_handler: FileHandler | None = None,
        max_message_size: int = DEFAULT_MAX_MESSAGE_SIZE,
    ):
        self.state_manager = state_manager
        self.file_handler = file_handler
        self.max_message_size = max_message_size
        self._connections: dict[str, WebSocketConnection] = {}
        self._message_handler: Callable[[str, dict], Awaitable[dict]] | None = None

    def register_message_handler(self, handler: Callable[[str, dict], Awaitable[dict]]):
        self._message_handler = handler

    async def handle_connection(self, session_id: str, send: Callable[[str], Awaitable[None]]):
        conn = WebSocketConnection(session_id, send)
        self._connections[session_id] = conn
        conn.state = ConnectionState.CONNECTED
        await conn.start_heartbeat()
        logger.info("WebSocket connected: %s", session_id)
        await conn.send_json({"type": "connected", "session_id": session_id})

    async def handle_disconnection(self, session_id: str):
        conn = self._connections.pop(session_id, None)
        if conn:
            await conn.close()
        await self.state_manager.clear_state(session_id)
        logger.info("WebSocket disconnected: %s", session_id)

    async def handle_message(self, session_id: str, raw: str):
        if len(raw.encode("utf-8")) > self.max_message_size:
            conn = self._connections.get(session_id)
            if conn:
                await conn.send_json({"type": "error", "code": "MESSAGE_TOO_LARGE", "message": "消息大小超过限制"})
            return

        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            conn = self._connections.get(session_id)
            if conn:
                await conn.send_json({"type": "error", "code": "INVALID_JSON", "message": "无效的JSON格式"})
            return

        msg_type = data.get("type", "")
        if msg_type == "pong":
            conn = self._connections.get(session_id)
            if conn:
                conn.handle_pong()
            return

        if not self._message_handler:
            conn = self._connections.get(session_id)
            if conn:
                await conn.send_json({"type": "error", "code": "NO_HANDLER", "message": "未注册消息处理器"})
            return

        try:
            result = await self._message_handler(session_id, data)
            conn = self._connections.get(session_id)
            if conn:
                await conn.send_json({"type": "response", "data": result})
        except Exception as e:
            logger.exception("Message handler error for session %s", session_id)
            conn = self._connections.get(session_id)
            if conn:
                await conn.send_json({"type": "error", "code": "HANDLER_ERROR", "message": str(e)})

    async def send_to_session(self, session_id: str, data: dict):
        conn = self._connections.get(session_id)
        if conn:
            await conn.send_json(data)

    async def broadcast(self, data: dict):
        for conn in list(self._connections.values()):
            try:
                await conn.send_json(data)
            except Exception:
                pass

    async def stream_to_session(self, session_id: str, chunk: str):
        conn = self._connections.get(session_id)
        if conn:
            await conn.send_json({"type": "stream", "data": chunk})

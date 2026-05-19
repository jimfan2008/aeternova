import asyncio
import json
import time
import logging
from enum import Enum

logger = logging.getLogger(__name__)

DEFAULT_HEARTBEAT_INTERVAL = 30
HEARTBEAT_TIMEOUT_THRESHOLD = 60
ANOMALY_CHECK_INTERVAL = 15


class HeartbeatStatus(Enum):
    NORMAL = "normal"
    DELAYED = "delayed"
    MISSED = "missed"


class HeartbeatReporter:
    def __init__(self, agent_id: str, redis_client=None, kafka_producer=None, interval: int = DEFAULT_HEARTBEAT_INTERVAL):
        self.agent_id = agent_id
        self._redis = redis_client
        self._kafka = kafka_producer
        self._interval = interval
        self._task: asyncio.Task | None = None
        self._running = False

    async def start(self):
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._heartbeat_loop())
        logger.info("Heartbeat started for agent: %s", self.agent_id)

    async def stop(self):
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()
        logger.info("Heartbeat stopped for agent: %s", self.agent_id)

    async def _heartbeat_loop(self):
        while self._running:
            try:
                await self._send_heartbeat()
                await asyncio.sleep(self._interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Heartbeat error for %s: %s", self.agent_id, e)
                await asyncio.sleep(5)

    async def _send_heartbeat(self):
        now = time.time()
        payload = {
            "agent_id": self.agent_id,
            "timestamp": now,
            "status": "alive",
            "interval": self._interval,
        }

        if self._redis:
            key = f"agent:heartbeat:{self.agent_id}"
            await self._redis.setex(key, HEARTBEAT_TIMEOUT_THRESHOLD + 10, json.dumps(payload))

        if self._kafka:
            await self._kafka.send("agent_heartbeat", value=json.dumps(payload).encode("utf-8"))

        logger.debug("Heartbeat sent for agent: %s", self.agent_id)

    async def report_anomaly(self, anomaly_type: str, details: dict):
        payload = {
            "agent_id": self.agent_id,
            "type": anomaly_type,
            "details": details,
            "timestamp": time.time(),
        }
        if self._kafka:
            await self._kafka.send("agent_anomaly", value=json.dumps(payload).encode("utf-8"))
        logger.warning("Anomaly reported for %s: %s", self.agent_id, anomaly_type)


class HeartbeatMonitor:
    def __init__(self, redis_client=None, kafka_consumer=None):
        self._redis = redis_client
        self._kafka = kafka_consumer
        self._task: asyncio.Task | None = None
        self._running = False
        self._anomaly_callbacks: list[callable] = []

    def on_anomaly(self, callback: callable):
        self._anomaly_callbacks.append(callback)

    async def start(self):
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._monitor_loop())
        logger.info("Heartbeat monitor started")

    async def stop(self):
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()

    async def _monitor_loop(self):
        while self._running:
            try:
                await self._check_heartbeats()
                await asyncio.sleep(ANOMALY_CHECK_INTERVAL)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Monitor error: %s", e)

    async def _check_heartbeats(self):
        if not self._redis:
            return

        now = time.time()
        pattern = "agent:heartbeat:*"
        cursor = 0

        while True:
            cursor, keys = await self._redis.scan(cursor=cursor, match=pattern, count=100)
            for key in keys:
                raw = await self._redis.get(key)
                if raw is None:
                    continue
                try:
                    data = json.loads(raw)
                    agent_id = data.get("agent_id", "")
                    last_time = data.get("timestamp", 0)
                    elapsed = now - last_time

                    if elapsed > HEARTBEAT_TIMEOUT_THRESHOLD:
                        status = HeartbeatStatus.MISSED
                        await self._trigger_anomaly(agent_id, "heartbeat_missed", {
                            "elapsed": elapsed, "threshold": HEARTBEAT_TIMEOUT_THRESHOLD
                        })
                    elif elapsed > HEARTBEAT_TIMEOUT_THRESHOLD * 0.8:
                        status = HeartbeatStatus.DELAYED
                    else:
                        status = HeartbeatStatus.NORMAL

                    await self._redis.setex(f"agent:status:{agent_id}", 120, status.value)
                except Exception:
                    pass

            if cursor == 0:
                break

    async def _trigger_anomaly(self, agent_id: str, anomaly_type: str, details: dict):
        for cb in self._anomaly_callbacks:
            try:
                if asyncio.iscoroutinefunction(cb):
                    await cb(agent_id, anomaly_type, details)
                else:
                    cb(agent_id, anomaly_type, details)
            except Exception as e:
                logger.error("Anomaly callback error: %s", e)

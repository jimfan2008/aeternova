"""
Aeternova - AI-native Enterprise Management System
FastAPI + Uvicorn + WebSocket Dialog + LangGraph Orchestrator
"""

import asyncio
import json
import logging
import os
import uuid
from contextlib import asynccontextmanager

logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO")),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("aeternova")

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("=== Starting Aeternova === Environment=%s", os.getenv("ENVIRONMENT", "development"))
    await init_infra()
    yield
    logger.info("=== Shutting down ===")
    await shutdown_infra()


from backend.infrastructure.connections import (
    init_pg, init_redis, init_milvus, init_neo4j,
    init_kafka, init_minio, shutdown_all,
)


async def init_infra():
    pg_dsn = os.getenv("PG_DSN")
    if pg_dsn:
        try:
            await init_pg(dsn=pg_dsn)
            logger.info("PostgreSQL connected via PG_DSN")
        except Exception as e:
            logger.warning("PostgreSQL failed: %s", e)
    else:
        pg = os.getenv("POSTGRES_HOST")
        if pg:
            pp = os.getenv("POSTGRES_PORT", "5432")
            pu = os.getenv("POSTGRES_USER", "postgres")
            pw = os.getenv("POSTGRES_PASSWORD", "postgres")
            pd = os.getenv("POSTGRES_DB", "aeternova")
            async_dsn = f"postgresql+asyncpg://{pu}:{pw}@{pg}:{pp}/{pd}"
            try:
                await init_pg(dsn=async_dsn)
                logger.info("PostgreSQL connected via POSTGRES_HOST")
            except Exception as e:
                logger.warning("PostgreSQL failed: %s", e)
        else:
            logger.info("PostgreSQL not configured (no PG_DSN or POSTGRES_HOST), skipping")

    try:
        await init_redis()
        logger.info("Redis connected")
    except Exception as e:
        logger.warning("Redis failed: %s", e)

    try:
        await init_milvus()
        logger.info("Milvus connected")
    except Exception as e:
        logger.warning("Milvus failed: %s", e)

    try:
        await init_neo4j()
        logger.info("Neo4j connected")
    except Exception as e:
        logger.warning("Neo4j failed: %s", e)

    if os.getenv("ENABLE_KAFKA", "").strip().lower() == "true":
        try:
            await init_kafka()
            logger.info("Kafka connected")
        except Exception as e:
            logger.warning("Kafka failed: %s", e)

    if os.getenv("ENABLE_MINIO", "").strip().lower() == "true":
        try:
            await init_minio()
            logger.info("MinIO connected")
        except Exception as e:
            logger.warning("MinIO failed: %s", e)

    logger.info("=== Infrastructure init complete ===")


async def shutdown_infra():
    await shutdown_all()


class MsgOut(BaseModel):
    type: str
    data: dict | str
    session_id: str


app = FastAPI(title="Aeternova | 恒衍", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


@app.get("/")
def root():
    return {"service": "Aeternova | 恒衍 — AI原生集团公司管理系统", "version": "0.1.0", "status": "running"}


@app.get("/health")
def health():
    return {"status": "healthy", "environment": os.getenv("ENVIRONMENT", "development")}


@app.get("/api/system/info")
def system_info():
    import platform, sys, multiprocessing
    return {
        "name": "Aeternova | 恒衍",
        "platform": platform.system(),
        "cpu_cores": multiprocessing.cpu_count() or 1,
        "python_version": sys.version.split()[0],
    }


@app.get("/api/system/resources")
def system_resources():
    try:
        import psutil
        mem = psutil.virtual_memory()
        return {
            "memory_total_gb": round(mem.total / 2**30, 1),
            "memory_available_gb": round(mem.available / 2**30, 1),
            "memory_used_percent": round(mem.percent, 1),
        }
    except ImportError:
        return {"error": "psutil not installed"}


@app.post("/api/v1/progenitor/bootstrap")
async def progenitor_bootstrap():
    try:
        from backend.progenitor.graph import graph
        initial_state = {"phase": "安装", "install_progress": {}, "init_config": {}, "created_agents": [], "system_knowledge_status": {}, "bootstrap_errors": []}
        result = await graph.ainvoke(initial_state)
        return {"status": "ok", "phase": result.get("phase", "unknown"), "created_agents": result.get("created_agents", []), "errors": result.get("bootstrap_errors", [])}
    except Exception as e:
        logger.error("Progenitor bootstrap failed: %s", e)
        return {"status": "error", "error": str(e)}


@app.get("/api/v1/progenitor/discover")
async def progenitor_discover_agents():
    try:
        from backend.progenitor.guide import _scan_external_agents
        agents = _scan_external_agents()
        return {"status": "ok", "count": len(agents), "agents": agents}
    except Exception as e:
        logger.error("Progenitor discovery failed: %s", e)
        return {"status": "error", "error": str(e)}


@app.websocket("/ws/dialog")
async def ws_dialog(websocket: WebSocket):
    await websocket.accept()
    session_id = str(uuid.uuid4())

    from backend.progenitor.guide import handle_dialog, SESSION_STATES as _guide_states, _welcome as _guide_welcome
    from backend.progenitor.guide import _initial_session as _guide_initial_session
    _guide_states[session_id] = _guide_initial_session()
    welcome = _guide_welcome(_guide_states[session_id])
    await websocket.send_json(MsgOut(
        type=welcome.get("type", "connected"),
        data={"message": welcome.get("content", "已连接到Aeternova系统，请输入指令"), "session_id": session_id},
        session_id=session_id,
    ).model_dump())

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                obj = json.loads(raw)
                user_message = obj.get("content", "") or obj.get("message", "") or raw
            except Exception:
                user_message = raw

            if not user_message.strip():
                continue

            try:
                from backend.orchestrator.master_graph import build_master_graph
                master = build_master_graph()
                state = {
                    "dialog_id": session_id,
                    "user_input": user_message,
                    "dialog_history": [],
                }
                result = await master.ainvoke(state)
                response_content = result.get("final_response", "")
                if not response_content:
                    intent = result.get("intent", {})
                    response_content = intent.get("description", "指令已处理")

                await websocket.send_json(MsgOut(
                    type="response",
                    data={"message": response_content},
                    session_id=session_id,
                ).model_dump())

            except Exception as e:
                logger.info("Orchestrator unavailable, using progenitor guide: %s", e)
                replies = await handle_dialog(session_id, user_message)
                for reply in replies:
                    await websocket.send_json(MsgOut(
                        type=reply.get("type", "response"),
                        data={"message": reply.get("content", "")},
                        session_id=session_id,
                    ).model_dump())

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected: %s", session_id)
    except Exception as e:
        logger.error("WebSocket error: %s", e)
        try:
            await websocket.close()
        except Exception:
            pass


@app.websocket("/ws")
async def ws_legacy(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            raw = await websocket.receive_text()
            await websocket.send_json(MsgOut(type="response", data=raw, session_id="legacy").model_dump())
    except WebSocketDisconnect:
        pass
    except Exception:
        pass

"""
Hermes Agent 服务适配器
支持 WebSocket 实时通信、HTTP API、MCP 协议等多种通信方式
"""

from typing import Any, Dict, Optional, AsyncGenerator
from datetime import datetime
import json
import asyncio
import logging
from enum import Enum

from fastapi import FastAPI, WebSocket, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
import uvicorn

logger = logging.getLogger(__name__)


# ==================== 数据模型 ====================

class AgentMessageType(str, Enum):
    """Agent 消息类型"""
    STARTUP_REQUEST = "startup_request"
    STATUS_QUERY = "status_query"
    LOG_STREAM = "log_stream"
    ERROR_REPORT = "error_report"
    TASK_RESULT = "task_result"
    HEARTBEAT = "heartbeat"


class AgentMessage(BaseModel):
    """Agent 消息格式"""
    message_id: str
    message_type: AgentMessageType
    timestamp: datetime = Field(default_factory=datetime.now)
    payload: Dict[str, Any] = Field(default_factory=dict)
    agent_id: str = "progenitor-001"


class StartupRequest(BaseModel):
    """冷启动请求"""
    config: Optional[Dict[str, Any]] = None
    async_mode: bool = False


class StartupResponse(BaseModel):
    """冷启动响应"""
    request_id: str
    status: str  # "started", "completed", "failed"
    message: str
    progress: Optional[Dict[str, Any]] = None
    result: Optional[Dict[str, Any]] = None


# ==================== WebSocket 管理器 ====================

class ConnectionManager:
    """WebSocket 连接管理"""
    
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, client_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[client_id] = websocket
        logger.info(f"客户端 {client_id} 已连接")
    
    def disconnect(self, client_id: str):
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            logger.info(f"客户端 {client_id} 已断开连接")
    
    async def broadcast(self, message: AgentMessage):
        """广播消息给所有连接的客户端"""
        for client_id, websocket in self.active_connections.items():
            try:
                await websocket.send_json(message.model_dump(mode="json"))
            except Exception as e:
                logger.error(f"发送消息到 {client_id} 失败: {e}")
    
    async def send_to_client(self, client_id: str, message: AgentMessage):
        """发送消息给特定客户端"""
        if client_id in self.active_connections:
            try:
                await self.active_connections[client_id].send_json(message.model_dump(mode="json"))
            except Exception as e:
                logger.error(f"发送消息到 {client_id} 失败: {e}")


# ==================== 任务管理 ====================

class StartupTaskManager:
    """冷启动任务管理"""
    
    def __init__(self):
        self.tasks: Dict[str, Dict[str, Any]] = {}
        self.connection_manager = ConnectionManager()
    
    async def start_startup_task(self, request_id: str, config: Optional[Dict[str, Any]] = None) -> str:
        """启动冷启动任务"""
        from backend.progenitor.progenitor_agent import ProgenitorHermesAgent
        
        # 记录任务
        self.tasks[request_id] = {
            "status": "running",
            "start_time": datetime.now(),
            "config": config,
            "agent": None,
            "result": None
        }
        
        # 创建 Agent
        agent = ProgenitorHermesAgent()
        self.tasks[request_id]["agent"] = agent
        
        # 在后台执行（如果 async_mode=True）
        logger.info(f"启动冷启动任务: {request_id}")
        
        return request_id
    
    async def get_task_status(self, request_id: str) -> Dict[str, Any]:
        """获取任务状态"""
        if request_id not in self.tasks:
            raise HTTPException(status_code=404, detail="任务不存在")
        
        task = self.tasks[request_id]
        agent = task.get("agent")
        
        if agent:
            agent_status = agent.get_status()
            return {
                "request_id": request_id,
                "status": task["status"],
                "start_time": task["start_time"],
                "agent_status": agent_status,
                "result": task.get("result")
            }
        
        return {
            "request_id": request_id,
            "status": task["status"],
            "start_time": task["start_time"]
        }
    
    async def execute_startup_sync(self, request_id: str, config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """同步执行冷启动"""
        from backend.progenitor.progenitor_agent import ProgenitorHermesAgent
        
        agent = ProgenitorHermesAgent()
        
        try:
            result = await agent.startup(config)
            
            self.tasks[request_id] = {
                "status": "completed",
                "start_time": datetime.now(),
                "end_time": datetime.now(),
                "result": result
            }
            
            return result
        except Exception as e:
            logger.error(f"冷启动执行失败: {e}")
            self.tasks[request_id] = {
                "status": "failed",
                "start_time": datetime.now(),
                "error": str(e)
            }
            raise


# ==================== FastAPI 应用 ====================

app = FastAPI(
    title="Aeternova Progenitor Hermes Agent",
    description="始祖数字员工 Hermes Agent 服务",
    version="1.0.0"
)

# 全局管理器
manager = ConnectionManager()
task_manager = StartupTaskManager()


# ==================== HTTP API 端点 ====================

@app.post("/api/v1/startup", response_model=StartupResponse)
async def startup(request: StartupRequest, background_tasks: BackgroundTasks) -> StartupResponse:
    """
    触发系统冷启动
    
    - **config**: 系统初始化配置
    - **async_mode**: 异步模式（True 返回任务 ID，False 同步执行）
    """
    import uuid
    request_id = str(uuid.uuid4())
    
    try:
        if request.async_mode:
            # 异步模式：返回任务 ID，在后台执行
            await task_manager.start_startup_task(request_id, request.config)
            background_tasks.add_task(
                task_manager.execute_startup_sync,
                request_id,
                request.config
            )
            return StartupResponse(
                request_id=request_id,
                status="started",
                message="冷启动已启动，请查询任务状态"
            )
        else:
            # 同步模式：阻塞等待结果
            result = await task_manager.execute_startup_sync(request_id, request.config)
            return StartupResponse(
                request_id=request_id,
                status="completed",
                message="冷启动完成",
                result=result
            )
    except Exception as e:
        logger.error(f"冷启动失败: {e}")
        return StartupResponse(
            request_id=request_id,
            status="failed",
            message=f"冷启动失败: {str(e)}"
        )


@app.get("/api/v1/startup/{request_id}/status")
async def get_startup_status(request_id: str) -> Dict[str, Any]:
    """获取冷启动任务状态"""
    return await task_manager.get_task_status(request_id)


@app.get("/api/v1/health")
async def health_check() -> Dict[str, str]:
    """健康检查"""
    return {
        "status": "healthy",
        "service": "progenitor-hermes-agent",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/api/v1/metrics")
async def get_metrics() -> Dict[str, Any]:
    """获取性能指标"""
    return {
        "active_connections": len(manager.active_connections),
        "active_tasks": len([t for t in task_manager.tasks.values() if t["status"] == "running"]),
        "completed_tasks": len([t for t in task_manager.tasks.values() if t["status"] == "completed"]),
        "failed_tasks": len([t for t in task_manager.tasks.values() if t["status"] == "failed"])
    }


# ==================== WebSocket 端点 ====================

@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    """WebSocket 连接端点"""
    await manager.connect(client_id, websocket)
    
    try:
        while True:
            # 接收客户端消息
            data = await websocket.receive_json()
            message = AgentMessage(**data)
            
            logger.info(f"收到消息: {message.message_type}")
            
            # 处理不同类型的消息
            if message.message_type == AgentMessageType.STARTUP_REQUEST:
                # 启动冷启动任务
                request_id = await task_manager.start_startup_task(
                    client_id,
                    message.payload.get("config")
                )
                
                response = AgentMessage(
                    message_id=message.message_id,
                    message_type=AgentMessageType.TASK_RESULT,
                    payload={"request_id": request_id, "status": "started"}
                )
                await manager.send_to_client(client_id, response)
                
                # 后台执行并定期推送进度
                asyncio.create_task(
                    stream_startup_progress(client_id, request_id, message.payload.get("config"))
                )
            
            elif message.message_type == AgentMessageType.STATUS_QUERY:
                # 查询任务状态
                try:
                    status = await task_manager.get_task_status(message.payload.get("request_id"))
                    response = AgentMessage(
                        message_id=message.message_id,
                        message_type=AgentMessageType.TASK_RESULT,
                        payload=status
                    )
                    await manager.send_to_client(client_id, response)
                except HTTPException as e:
                    response = AgentMessage(
                        message_id=message.message_id,
                        message_type=AgentMessageType.ERROR_REPORT,
                        payload={"error": e.detail}
                    )
                    await manager.send_to_client(client_id, response)
            
            elif message.message_type == AgentMessageType.HEARTBEAT:
                # 心跳应答
                response = AgentMessage(
                    message_id=message.message_id,
                    message_type=AgentMessageType.HEARTBEAT,
                    payload={"timestamp": datetime.now().isoformat()}
                )
                await manager.send_to_client(client_id, response)
    
    except Exception as e:
        logger.error(f"WebSocket 错误: {e}")
    finally:
        manager.disconnect(client_id)


async def stream_startup_progress(client_id: str, request_id: str, config: Optional[Dict[str, Any]]):
    """流式推送冷启动进度"""
    from backend.progenitor.progenitor_agent import ProgenitorHermesAgent
    
    agent = ProgenitorHermesAgent()
    task_manager.tasks[request_id]["agent"] = agent
    
    try:
        # 执行冷启动
        result = await agent.startup(config)
        
        # 推送最终结果
        response = AgentMessage(
            message_id=f"result-{request_id}",
            message_type=AgentMessageType.TASK_RESULT,
            payload=result
        )
        await manager.send_to_client(client_id, response)
        
        task_manager.tasks[request_id]["status"] = "completed"
        task_manager.tasks[request_id]["result"] = result
    
    except Exception as e:
        logger.error(f"冷启动执行错误: {e}")
        response = AgentMessage(
            message_id=f"error-{request_id}",
            message_type=AgentMessageType.ERROR_REPORT,
            payload={"error": str(e)}
        )
        await manager.send_to_client(client_id, response)
        
        task_manager.tasks[request_id]["status"] = "failed"


# ==================== MCP 适配器 ====================

class MCPAdapter:
    """MCP 协议适配器"""
    
    @staticmethod
    async def handle_mcp_request(method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """处理 MCP 请求"""
        if method == "agent/startup":
            request_id = params.get("request_id", "")
            config = params.get("config")
            result = await task_manager.execute_startup_sync(request_id, config)
            return {"jsonrpc": "2.0", "result": result}
        
        elif method == "agent/status":
            request_id = params.get("request_id", "")
            status = await task_manager.get_task_status(request_id)
            return {"jsonrpc": "2.0", "result": status}
        
        else:
            return {
                "jsonrpc": "2.0",
                "error": {"code": -32601, "message": f"未知方法: {method}"}
            }


@app.post("/mcp")
async def mcp_handler(request_data: Dict[str, Any]) -> Dict[str, Any]:
    """MCP 协议处理端点"""
    return await MCPAdapter.handle_mcp_request(
        request_data.get("method"),
        request_data.get("params", {})
    )


# ==================== 主程序 ====================

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("=" * 60)
    print("启动始祖数字员工 Hermes Agent 服务")
    print("=" * 60)
    print("API: http://localhost:8000/docs")
    print("WebSocket: ws://localhost:8000/ws/client-001")
    print("=" * 60)
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )

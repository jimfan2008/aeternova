"""
数字员工管理 API
FastAPI 接口
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime
import asyncio
import json

# 导入组件
from .agent_manager import AgentManager, AgentStatus, DigitalAgent
from .memory_system import MemoryManager, Memory
from .skill_system import SkillRegistry, SkillGenerator, SkillExecutor, BUILTIN_SKILLS

# 创建应用
app = FastAPI(title="Aeternova Agent Manager", version="1.0.0")

# 添加 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化管理器
agent_manager = AgentManager()
memory_manager = MemoryManager()
skill_generator = SkillGenerator()

# WebSocket 连接管理
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, agent_id: str):
        await websocket.accept()
        if agent_id not in self.active_connections:
            self.active_connections[agent_id] = []
        self.active_connections[agent_id].append(websocket)
    
    def disconnect(self, websocket: WebSocket, agent_id: str):
        if agent_id in self.active_connections:
            if websocket in self.active_connections[agent_id]:
                self.active_connections[agent_id].remove(websocket)

manager = ConnectionManager()


# ==================== 数据模型 ====================

class CreateAgentRequest(BaseModel):
    name: str
    description: Optional[str] = ""
    llm_provider: Optional[str] = "openai"
    llm_model: Optional[str] = "gpt-4"

class UpdateAgentRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    llm_provider: Optional[str] = None
    llm_model: Optional[str] = None

class ChatRequest(BaseModel):
    message: str
    stream: Optional[bool] = False

class AddMemoryRequest(BaseModel):
    content: str
    category: Optional[str] = "general"
    importance: Optional[float] = 0.5

class GenerateSkillRequest(BaseModel):
    requirement: str

class InstallSkillRequest(BaseModel):
    name: str
    source: Optional[str] = "builtin"  # builtin | marketplace | custom


# ==================== 数字员工管理 API ====================

@app.post("/api/v1/agents", response_model=Dict[str, Any])
async def create_agent(request: CreateAgentRequest):
    """创建新的数字员工"""
    try:
        agent = await agent_manager.create_agent(
            name=request.name,
            description=request.description,
            llm_provider=request.llm_provider,
            llm_model=request.llm_model
        )
        return agent.to_dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/agents", response_model=List[Dict[str, Any]])
async def list_agents():
    """列出所有数字员工"""
    agents = agent_manager.list_agents()
    return [agent.to_dict() for agent in agents]

@app.get("/api/v1/agents/{agent_id}", response_model=Dict[str, Any])
async def get_agent(agent_id: str):
    """获取数字员工详情"""
    agent = agent_manager.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent.to_dict()

@app.put("/api/v1/agents/{agent_id}", response_model=Dict[str, Any])
async def update_agent(agent_id: str, request: UpdateAgentRequest):
    """更新数字员工配置"""
    agent = agent_manager.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    if request.name:
        agent.name = request.name
    if request.description:
        agent.description = request.description
    if request.llm_provider:
        agent.llm_provider = request.llm_provider
    if request.llm_model:
        agent.llm_model = request.llm_model
    
    agent.updated_at = datetime.now()
    agent_manager._save_agents()
    
    return agent.to_dict()

@app.delete("/api/v1/agents/{agent_id}")
async def delete_agent(agent_id: str):
    """删除数字员工"""
    try:
        await agent_manager.delete_agent(agent_id)
        return {"status": "deleted", "agent_id": agent_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/agents/{agent_id}/start")
async def start_agent(agent_id: str):
    """启动数字员工"""
    try:
        await agent_manager.start_agent(agent_id)
        agent = agent_manager.get_agent(agent_id)
        return {"status": "started", "agent_id": agent_id, "container_id": agent.container_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/agents/{agent_id}/stop")
async def stop_agent(agent_id: str):
    """停止数字员工"""
    try:
        await agent_manager.stop_agent(agent_id)
        return {"status": "stopped", "agent_id": agent_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/agents/{agent_id}/restart")
async def restart_agent(agent_id: str):
    """重启数字员工"""
    try:
        await agent_manager.stop_agent(agent_id)
        await agent_manager.start_agent(agent_id)
        agent = agent_manager.get_agent(agent_id)
        return {"status": "restarted", "agent_id": agent_id, "container_id": agent.container_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 记忆管理 API ====================

@app.get("/api/v1/agents/{agent_id}/memory", response_model=List[Dict[str, Any]])
async def get_memories(agent_id: str, category: Optional[str] = None, limit: int = 100):
    """获取数字员工的记忆"""
    store = memory_manager.get_store(agent_id)
    memories = store.get_memories(agent_id, category=category, limit=limit)
    return [m.to_dict() for m in memories]

@app.post("/api/v1/agents/{agent_id}/memory", response_model=Dict[str, Any])
async def add_memory(agent_id: str, request: AddMemoryRequest):
    """添加新记忆"""
    try:
        memory = await memory_manager.add_memory(
            agent_id=agent_id,
            content=request.content,
            category=request.category,
            importance=request.importance
        )
        return memory.to_dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/agents/{agent_id}/memory/search", response_model=List[Dict[str, Any]])
async def search_memories(agent_id: str, query: str, limit: int = 10):
    """搜索记忆"""
    memories = await memory_manager.retrieve_memories(agent_id, query, limit=limit)
    return [m.to_dict() for m in memories]

@app.delete("/api/v1/agents/{agent_id}/memory/{memory_id}")
async def delete_memory(agent_id: str, memory_id: str):
    """删除记忆"""
    store = memory_manager.get_store(agent_id)
    success = store.delete_memory(memory_id)
    if not success:
        raise HTTPException(status_code=404, detail="Memory not found")
    return {"status": "deleted", "memory_id": memory_id}

@app.get("/api/v1/agents/{agent_id}/memory/stats")
async def get_memory_stats(agent_id: str):
    """获取记忆统计"""
    store = memory_manager.get_store(agent_id)
    return store.get_stats(agent_id)


# ==================== 技能管理 API ====================

@app.get("/api/v1/agents/{agent_id}/skills", response_model=List[Dict[str, Any]])
async def get_skills(agent_id: str):
    """获取数字员工的技能列表"""
    skills_dir = f"/data/agents/{agent_id}/skills"
    registry = SkillRegistry(skills_dir)
    skills = registry.get_agent_skills(agent_id)
    
    # 添加内置技能
    result = [s.to_dict() for s in skills]
    for skill_id, skill_info in BUILTIN_SKILLS.items():
        result.append({
            'id': skill_id,
            'agent_id': agent_id,
            'name': skill_info['name'],
            'description': skill_info['description'],
            'version': 'builtin',
            'enabled': True,
            'builtin': True,
        })
    
    return result

@app.post("/api/v1/agents/{agent_id}/skills", response_model=Dict[str, Any])
async def generate_skill(agent_id: str, request: GenerateSkillRequest):
    """AI生成新技能"""
    try:
        skills_dir = "/data/agents"
        skill = await skill_generator.generate_skill(
            agent_id=agent_id,
            requirement=request.requirement,
            skills_dir=skills_dir
        )
        if skill:
            return skill.to_dict()
        else:
            raise HTTPException(status_code=500, detail="Failed to generate skill")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/agents/{agent_id}/skills/install")
async def install_skill(agent_id: str, request: InstallSkillRequest):
    """安装技能"""
    skills_dir = f"/data/agents/{agent_id}/skills"
    registry = SkillRegistry(skills_dir)
    
    if request.source == "builtin" and request.name in BUILTIN_SKILLS:
        # 安装内置技能
        skill_info = BUILTIN_SKILLS[request.name]
        skill = registry.register_skill(
            agent_id=agent_id,
            name=skill_info['name'],
            description=skill_info['description'],
            version='builtin',
            code_path=f"builtin://{request.name}",
            manifest={'source': 'builtin', 'code': skill_info['code']}
        )
        return skill.to_dict()
    else:
        raise HTTPException(status_code=404, detail=f"Skill '{request.name}' not found")

@app.delete("/api/v1/agents/{agent_id}/skills/{skill_id}")
async def uninstall_skill(agent_id: str, skill_id: str):
    """卸载技能"""
    skills_dir = f"/data/agents/{agent_id}/skills"
    registry = SkillRegistry(skills_dir)
    
    if registry.unregister_skill(skill_id):
        return {"status": "uninstalled", "skill_id": skill_id}
    else:
        # 可能是内置技能
        if skill_id in BUILTIN_SKILLS:
            return {"status": "builtin", "message": "Built-in skills cannot be uninstalled"}
        raise HTTPException(status_code=404, detail="Skill not found")


# ==================== 对话 API ====================

@app.post("/api/v1/agents/{agent_id}/chat")
async def chat(agent_id: str, request: ChatRequest):
    """发送消息给数字员工"""
    try:
        agent = agent_manager.get_agent(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        if agent.status != AgentStatus.RUNNING:
            raise HTTPException(status_code=400, detail="Agent is not running")
        
        # 获取相关记忆
        memories = await memory_manager.retrieve_memories(agent_id, request.message, limit=5)
        
        # 构建上下文
        context = {
            'agent_id': agent_id,
            'agent_name': agent.name,
            'memories': [m.content for m in memories],
            'timestamp': datetime.now().isoformat(),
        }
        
        # 这里应该调用实际的 AI 模型
        # 暂时返回模拟响应
        response = f"[{agent.name}] 我收到了你的消息: {request.message}\n\n相关记忆: {len(memories)}条"
        
        # 保存对话到记忆
        await memory_manager.add_memory(
            agent_id=agent_id,
            content=f"用户: {request.message}",
            category="conversation"
        )
        await memory_manager.add_memory(
            agent_id=agent_id,
            content=f"{agent.name}: {response}",
            category="conversation"
        )
        
        return {
            "agent_id": agent_id,
            "agent_name": agent.name,
            "message": response,
            "memories_count": len(memories),
            "timestamp": datetime.now().isoformat(),
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.websocket("/ws/agents/{agent_id}/chat")
async def websocket_chat(websocket: WebSocket, agent_id: str):
    """WebSocket 对话"""
    await manager.connect(websocket, agent_id)
    
    try:
        agent = agent_manager.get_agent(agent_id)
        if not agent:
            await websocket.send_json({"error": "Agent not found"})
            return
        
        while True:
            # 接收消息
            data = await websocket.receive_text()
            message_data = json.loads(data)
            message = message_data.get("message", "")
            
            # 获取相关记忆
            memories = await memory_manager.retrieve_memories(agent_id, message, limit=5)
            
            # 模拟AI响应
            response = f"[{agent.name}] 我收到了: {message}"
            
            # 发送响应
            await websocket.send_json({
                "type": "response",
                "agent_id": agent_id,
                "agent_name": agent.name,
                "message": response,
                "memories_count": len(memories),
            })
            
    except WebSocketDisconnect:
        manager.disconnect(websocket, agent_id)
    except Exception as e:
        await websocket.send_json({"error": str(e)})
        manager.disconnect(websocket, agent_id)


# ==================== 健康检查 ====================

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "agent-manager",
        "version": "1.0.0",
        "agents_count": len(agent_manager.list_agents()),
    }


# 导出应用
__all__ = ['app']

"""
Aeternova 数字员工管理系统
基于 zeroclaw 的智能体容器编排
"""

import asyncio
import docker
import uuid
import json
import os
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, asdict
from enum import Enum

class AgentStatus(Enum):
    CREATING = "creating"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    STOPPED = "stopped"
    ERROR = "error"
    DELETED = "deleted"

@dataclass
class DigitalAgent:
    id: str
    name: str
    description: str
    llm_provider: str
    llm_model: str
    container_id: Optional[str] = None
    workspace_path: Optional[str] = None
    memory_volume: Optional[str] = None
    skills_volume: Optional[str] = None
    status: AgentStatus = AgentStatus.CREATING
    created_at: datetime = None
    updated_at: datetime = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.updated_at is None:
            self.updated_at = datetime.now()
    
    def to_dict(self) -> dict:
        data = asdict(self)
        data['status'] = self.status.value
        data['created_at'] = self.created_at.isoformat()
        data['updated_at'] = self.updated_at.isoformat()
        return data

class AgentManager:
    def __init__(self, base_path: str = "/data/agents"):
        self.client = docker.from_env()
        self.base_path = Path(base_path)
        self.agents: Dict[str, DigitalAgent] = {}
        self.agents_file = self.base_path / "agents.json"
        self._load_agents()
    
    def _load_agents(self):
        """从磁盘加载已保存的数字员工"""
        if self.agents_file.exists():
            try:
                with open(self.agents_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for agent_data in data:
                        agent_data['status'] = AgentStatus(agent_data['status'])
                        agent_data['created_at'] = datetime.fromisoformat(agent_data['created_at'])
                        agent_data['updated_at'] = datetime.fromisoformat(agent_data['updated_at'])
                        self.agents[agent_data['id']] = DigitalAgent(**agent_data)
            except Exception as e:
                print(f"加载数字员工失败: {e}")
    
    def _save_agents(self):
        """保存数字员工到磁盘"""
        self.base_path.mkdir(parents=True, exist_ok=True)
        with open(self.agents_file, 'w', encoding='utf-8') as f:
            json.dump([agent.to_dict() for agent in self.agents.values()], f, ensure_ascii=False, indent=2)
    
    async def create_agent(
        self,
        name: str,
        description: str = "",
        llm_provider: str = "openai",
        llm_model: str = "gpt-4"
    ) -> DigitalAgent:
        """创建新的数字员工"""
        agent_id = str(uuid.uuid4())
        
        # 创建工作空间目录
        agent_path = self.base_path / agent_id
        workspace_path = agent_path / "workspace"
        memory_path = agent_path / "memory"
        skills_path = agent_path / "skills"
        logs_path = agent_path / "logs"
        
        for path in [workspace_path, memory_path, skills_path, logs_path]:
            path.mkdir(parents=True, exist_ok=True)
        
        # 创建配置文件
        config_path = agent_path / "config.toml"
        await self._create_config(config_path, agent_id, name, description, llm_provider, llm_model)
        
        # 创建Docker卷
        memory_volume_name = f"agent_{agent_id}_memory"
        skills_volume_name = f"agent_{agent_id}_skills"
        
        try:
            self.client.volumes.create(name=memory_volume_name)
            self.client.volumes.create(name=skills_volume_name)
        except Exception as e:
            print(f"创建卷失败: {e}")
        
        # 创建数字员工对象
        agent = DigitalAgent(
            id=agent_id,
            name=name,
            description=description,
            llm_provider=llm_provider,
            llm_model=llm_model,
            workspace_path=str(workspace_path),
            memory_volume=memory_volume_name,
            skills_volume=skills_volume_name,
            status=AgentStatus.CREATED
        )
        
        self.agents[agent_id] = agent
        self._save_agents()
        
        return agent
    
    async def _create_config(
        self,
        config_path: Path,
        agent_id: str,
        name: str,
        description: str,
        llm_provider: str,
        llm_model: str
    ):
        """生成数字员工配置文件"""
        config_template = f"""# ZeroClaw Agent Configuration
# Agent ID: {agent_id}

[agent]
name = "{name}"
description = "{description}"
autonomy = "supervised"

[providers.models.{llm_provider}]
provider = "{llm_provider}"
model = "{llm_model}"

default_provider = "{llm_provider}"
default_model = "{llm_model}"

[tools]
enabled = ["shell", "http", "filesystem"]

[memory]
type = "sqlite"
path = "/data/memory/conversations.db"

[skills]
directory = "/data/skills"

[logging]
level = "info"
path = "/data/logs/agent.log"

[gateway]
enabled = true
port = 8080
ws_port = 9090
"""
        with open(config_path, 'w', encoding='utf-8') as f:
            f.write(config_template)
    
    async def start_agent(self, agent_id: str) -> bool:
        """启动数字员工容器"""
        if agent_id not in self.agents:
            raise ValueError(f"Agent {agent_id} not found")
        
        agent = self.agents[agent_id]
        agent.status = AgentStatus.STARTING
        agent.updated_at = datetime.now()
        
        try:
            # 容器配置
            container_config = {
                'image': 'zeroclaw/agent:latest',
                'name': f'aeternova-agent-{agent_id[:8]}',
                'detach': True,
                'ports': {f'{8080+len(self.agents)}/tcp': None},
                'volumes': {
                    agent.workspace_path: {'bind': '/workspace', 'mode': 'rw'},
                    agent.memory_volume: {'bind': '/data/memory', 'mode': 'rw'},
                    agent.skills_volume: {'bind': '/data/skills', 'mode': 'rw'},
                },
                'environment': {
                    'AGENT_ID': agent_id,
                    'AGENT_NAME': agent.name,
                    'LLM_PROVIDER': agent.llm_provider,
                    'LLM_MODEL': agent.llm_model,
                },
                'mem_limit': '2g',
                'cpu_period': 100000,
                'cpu_quota': 200000,  # 2 CPU cores
            }
            
            # 启动容器
            container = self.client.containers.run(**container_config)
            agent.container_id = container.id
            agent.status = AgentStatus.RUNNING
            agent.updated_at = datetime.now()
            self._save_agents()
            
            return True
            
        except Exception as e:
            agent.status = AgentStatus.ERROR
            agent.updated_at = datetime.now()
            self._save_agents()
            raise Exception(f"启动容器失败: {e}")
    
    async def stop_agent(self, agent_id: str) -> bool:
        """停止数字员工容器"""
        if agent_id not in self.agents:
            raise ValueError(f"Agent {agent_id} not found")
        
        agent = self.agents[agent_id]
        
        if agent.container_id:
            try:
                container = self.client.containers.get(agent.container_id)
                container.stop(timeout=10)
            except Exception as e:
                print(f"停止容器失败: {e}")
        
        agent.status = AgentStatus.STOPPED
        agent.updated_at = datetime.now()
        self._save_agents()
        
        return True
    
    async def delete_agent(self, agent_id: str) -> bool:
        """删除数字员工"""
        if agent_id not in self.agents:
            raise ValueError(f"Agent {agent_id} not found")
        
        agent = self.agents[agent_id]
        
        # 停止并删除容器
        if agent.container_id:
            try:
                container = self.client.containers.get(agent.container_id)
                container.stop(timeout=5)
                container.remove()
            except Exception as e:
                print(f"删除容器失败: {e}")
        
        # 删除卷
        for volume_name in [agent.memory_volume, agent.skills_volume]:
            if volume_name:
                try:
                    volume = self.client.volumes.get(volume_name)
                    volume.remove()
                except Exception as e:
                    print(f"删除卷失败: {e}")
        
        # 删除工作空间
        if agent.workspace_path:
            import shutil
            try:
                shutil.rmtree(agent.workspace_path, ignore_errors=True)
            except Exception as e:
                print(f"删除工作空间失败: {e}")
        
        agent.status = AgentStatus.DELETED
        del self.agents[agent_id]
        self._save_agents()
        
        return True
    
    def get_agent(self, agent_id: str) -> Optional[DigitalAgent]:
        """获取数字员工"""
        return self.agents.get(agent_id)
    
    def list_agents(self) -> List[DigitalAgent]:
        """列出所有数字员工"""
        return list(self.agents.values())
    
    async def send_message(self, agent_id: str, message: str) -> str:
        """向数字员工发送消息"""
        agent = self.get_agent(agent_id)
        if not agent:
            raise ValueError(f"Agent {agent_id} not found")
        
        if agent.status != AgentStatus.RUNNING:
            raise ValueError(f"Agent {agent_id} is not running")
        
        # 通过容器内部API发送消息
        # 这里需要实现 zeroclaw 的 API 调用
        return await self._call_agent_api(agent, "chat", {"message": message})
    
    async def _call_agent_api(self, agent: DigitalAgent, endpoint: str, data: dict) -> str:
        """调用数字员工内部API"""
        # 这里需要实现实际的 API 调用逻辑
        # 可以通过 Docker API 或者容器内部的网络调用
        pass


# 全局实例
agent_manager = AgentManager()

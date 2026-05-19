"""
Aeternova 数字员工管理模块
基于 zeroclaw 的智能体容器编排系统
"""

from .agent_manager import AgentManager, AgentStatus, DigitalAgent, agent_manager
from .memory_system import MemoryManager, Memory, memory_manager
from .skill_system import SkillRegistry, SkillGenerator, SkillExecutor, Skill, BUILTIN_SKILLS
from .api import app

__all__ = [
    'AgentManager',
    'AgentStatus', 
    'DigitalAgent',
    'agent_manager',
    'MemoryManager',
    'Memory',
    'memory_manager',
    'SkillRegistry',
    'SkillGenerator',
    'SkillExecutor',
    'Skill',
    'BUILTIN_SKILLS',
    'app',
]

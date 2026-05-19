"""
数字员工技能系统
技能生成、安装、执行
"""

import os
import json
import asyncio
import subprocess
from pathlib import Path
from typing import List, Optional, Dict, Any, Callable
from dataclasses import dataclass
from datetime import datetime
import uuid

@dataclass
class Skill:
    id: str
    agent_id: str
    name: str
    description: str
    version: str
    code_path: str
    enabled: bool
    manifest: Dict[str, Any]
    created_at: datetime = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()
    
    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'agent_id': self.agent_id,
            'name': self.name,
            'description': self.description,
            'version': self.version,
            'code_path': self.code_path,
            'enabled': self.enabled,
            'manifest': self.manifest,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

class SkillRegistry:
    """技能注册表"""
    
    def __init__(self, skills_dir: str):
        self.skills_dir = Path(skills_dir)
        self.skills_dir.mkdir(parents=True, exist_ok=True)
        self.registry_file = self.skills_dir / "skill_registry.json"
        self.skills: Dict[str, Skill] = {}
        self._load_registry()
    
    def _load_registry(self):
        """加载技能注册表"""
        if self.registry_file.exists():
            try:
                with open(self.registry_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for skill_data in data:
                        skill_data['created_at'] = datetime.fromisoformat(skill_data['created_at'])
                        self.skills[skill_data['id']] = Skill(**skill_data)
            except Exception as e:
                print(f"加载技能注册表失败: {e}")
    
    def _save_registry(self):
        """保存技能注册表"""
        with open(self.registry_file, 'w', encoding='utf-8') as f:
            json.dump([skill.to_dict() for skill in self.skills.values()], f, ensure_ascii=False, indent=2)
    
    def register_skill(
        self,
        agent_id: str,
        name: str,
        description: str,
        version: str,
        code_path: str,
        manifest: Dict[str, Any]
    ) -> Skill:
        """注册新技能"""
        skill_id = str(uuid.uuid4())
        
        skill = Skill(
            id=skill_id,
            agent_id=agent_id,
            name=name,
            description=description,
            version=version,
            code_path=code_path,
            enabled=True,
            manifest=manifest
        )
        
        self.skills[skill_id] = skill
        self._save_registry()
        
        return skill
    
    def get_skill(self, skill_id: str) -> Optional[Skill]:
        """获取技能"""
        return self.skills.get(skill_id)
    
    def get_agent_skills(self, agent_id: str) -> List[Skill]:
        """获取数字员工的所有技能"""
        return [s for s in self.skills.values() if s.agent_id == agent_id]
    
    def enable_skill(self, skill_id: str) -> bool:
        """启用技能"""
        if skill_id in self.skills:
            self.skills[skill_id].enabled = True
            self._save_registry()
            return True
        return False
    
    def disable_skill(self, skill_id: str) -> bool:
        """禁用技能"""
        if skill_id in self.skills:
            self.skills[skill_id].enabled = False
            self._save_registry()
            return True
        return False
    
    def unregister_skill(self, skill_id: str) -> bool:
        """注销技能"""
        if skill_id in self.skills:
            skill = self.skills[skill_id]
            
            # 删除技能文件
            skill_path = Path(skill.code_path)
            if skill_path.exists():
                import shutil
                shutil.rmtree(skill_path.parent, ignore_errors=True)
            
            del self.skills[skill_id]
            self._save_registry()
            return True
        return False


class SkillGenerator:
    """技能生成器 - AI生成技能代码"""
    
    def __init__(self, llm_api_key: str = None):
        self.llm_api_key = llm_api_key
    
    async def generate_skill(
        self,
        agent_id: str,
        requirement: str,
        skills_dir: str
    ) -> Optional[Skill]:
        """根据需求生成技能"""
        
        # 1. 分析需求
        analysis = await self._analyze_requirement(requirement)
        
        # 2. 生成技能代码
        code = await self._generate_code(analysis)
        
        # 3. 保存技能
        skill_path = Path(skills_dir) / agent_id / "skills" / analysis['name']
        skill_path.mkdir(parents=True, exist_ok=True)
        
        # 保存主文件
        main_file = skill_path / "main.py"
        with open(main_file, 'w', encoding='utf-8') as f:
            f.write(code['main'])
        
        # 保存配置
        config_file = skill_path / "config.json"
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(analysis['config'], f, ensure_ascii=False, indent=2)
        
        # 4. 创建manifest
        manifest = {
            'name': analysis['name'],
            'description': analysis['description'],
            'version': '1.0.0',
            'entry_point': 'main.py',
            'dependencies': analysis.get('dependencies', []),
            'tools': analysis.get('tools', []),
        }
        
        manifest_file = skill_path / "manifest.toml"
        with open(manifest_file, 'w', encoding='utf-8') as f:
            f.write(f"name = \"{manifest['name']}\"\n")
            f.write(f"description = \"{manifest['description']}\"\n")
            f.write(f"version = \"{manifest['version']}\"\n")
            f.write(f"entry_point = \"{manifest['entry_point']}\"\n")
        
        # 5. 注册技能
        registry = SkillRegistry(skills_dir)
        skill = registry.register_skill(
            agent_id=agent_id,
            name=manifest['name'],
            description=manifest['description'],
            version=manifest['version'],
            code_path=str(main_file),
            manifest=manifest
        )
        
        return skill
    
    async def _analyze_requirement(self, requirement: str) -> Dict[str, Any]:
        """分析技能需求"""
        # 简单的需求分析
        # 实际应该调用 LLM 进行分析
        
        analysis = {
            'name': requirement.split()[0] if requirement.split() else 'custom_skill',
            'description': requirement,
            'config': {
                'timeout': 60,
                'retry': 3,
            },
            'dependencies': [],
            'tools': [],
        }
        
        # 检测需要的工具
        if '文件' in requirement or '读取' in requirement or '写入' in requirement:
            analysis['tools'].append('filesystem')
        
        if '搜索' in requirement or '网络' in requirement:
            analysis['tools'].append('http')
        
        if '代码' in requirement or '运行' in requirement:
            analysis['tools'].append('shell')
        
        return analysis
    
    async def _generate_code(self, analysis: Dict[str, Any]) -> Dict[str, str]:
        """生成技能代码"""
        # 这里是简化的代码生成
        # 实际应该调用 LLM 生成完整代码
        
        name = analysis['name']
        
        code = f'''"""
{analysis['description']}
自动生成的技能
"""

import json
import asyncio
from typing import Dict, Any

class {name.replace('-', '_').title().replace('_', '')}Skill:
    def __init__(self, context: Dict[str, Any]):
        self.context = context
        self.tools = context.get('tools', {{}})
    
    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """执行技能"""
        # TODO: 实现技能逻辑
        result = {{
            'status': 'success',
            'message': '技能执行中...',
            'params': params,
        }}
        return result
    
    async def cleanup(self):
        """清理资源"""
        pass

# 导出函数
async def run(context: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
    skill = {name.replace('-', '_').title().replace('_', '')}Skill(context)
    try:
        return await skill.execute(params)
    finally:
        await skill.cleanup()
'''
        
        return {'main': code}


def install_cold_start_skill(agent_id: str, agent_name: str, skills_dir: str = '/data/agents') -> Skill:
    """为 Agent 创建冷启动 Skill，并持久化到本地技能目录。"""
    skill_name = 'cold_start'
    skill_path = Path(skills_dir) / agent_id / 'skills' / skill_name
    skill_path.mkdir(parents=True, exist_ok=True)

    main_code = '''"""
冷启动技能：{agent_name}
提供基础的文件、网络和记忆访问接口。
"""

import json
import asyncio
from typing import Dict, Any

async def run(context: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
    """执行冷启动技能。"""
    action = params.get('action', 'status')
    if action == 'status':
        return {
            'status': 'ok',
            'message': 'Cold start skill ready for agent.',
            'agent_name': '{agent_name}',
            'tools': context.get('tools', {}).keys(),
        }

    if action == 'memory_check':
        return {
            'status': 'ok',
            'message': 'Memory persistence available.',
            'memory': context.get('memory', {}),
        }

    if action == 'read_file':
        path = params.get('path')
        if not path:
            return {'status': 'error', 'message': '缺少 path 参数'}
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return {'status': 'ok', 'content': f.read()}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    if action == 'http_get':
        url = params.get('url')
        if not url:
            return {'status': 'error', 'message': '缺少 url 参数'}
        try:
            import urllib.request
            with urllib.request.urlopen(url, timeout=10) as resp:
                return {'status': 'ok', 'code': resp.getcode(), 'content': resp.read().decode('utf-8', errors='ignore')}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    return {'status': 'error', 'message': f'未知动作: {action}'}
'''.replace('{agent_name}', agent_name)

    with open(skill_path / 'main.py', 'w', encoding='utf-8') as f:
        f.write(main_code)

    config = {
        'timeout': 120,
        'retry': 2,
        'tools': ['filesystem', 'http', 'memory'],
    }
    with open(skill_path / 'config.json', 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

    manifest = {
        'name': 'cold_start',
        'description': f'冷启动技能，支持 {agent_name} 的初始化、文件访问、网络请求和记忆检查。',
        'version': '1.0.0',
        'entry_point': 'main.py',
        'dependencies': ['urllib'],
        'tools': ['filesystem', 'http', 'memory'],
    }
    with open(skill_path / 'manifest.toml', 'w', encoding='utf-8') as f:
        f.write(f'name = "{manifest["name"]}"\n')
        f.write(f'description = "{manifest["description"]}"\n')
        f.write(f'version = "{manifest["version"]}"\n')
        f.write(f'entry_point = "{manifest["entry_point"]}"\n')

    registry = SkillRegistry(skills_dir)
    return registry.register_skill(
        agent_id=agent_id,
        name=manifest['name'],
        description=manifest['description'],
        version=manifest['version'],
        code_path=str(skill_path / 'main.py'),
        manifest=manifest,
    )


class SkillExecutor:
    """技能执行器"""
    
    def __init__(self, skills_dir: str):
        self.skills_dir = Path(skills_dir)
        self._imported_skills: Dict[str, Callable] = {}
    
    async def execute_skill(
        self,
        skill_id: str,
        params: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """执行技能"""
        # 导入技能模块
        skill_module = await self._import_skill(skill_id)
        
        if not skill_module:
            return {
                'status': 'error',
                'message': f'Skill {skill_id} not found'
            }
        
        # 执行技能
        try:
            result = await skill_module(context, params)
            return {
                'status': 'success',
                'result': result
            }
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }
    
    async def _import_skill(self, skill_id: str) -> Optional[Callable]:
        """动态导入技能"""
        if skill_id in self._imported_skills:
            return self._imported_skills[skill_id]
        
        # 实际应该从数据库读取技能路径并导入
        # 这里简化处理
        return None


# 内置技能
BUILTIN_SKILLS = {
    'file_reader': {
        'name': '文件读取',
        'description': '读取文件内容',
        'tools': ['filesystem'],
        'code': '''
async def run(context, params):
    path = params.get('path')
    with open(path, 'r', encoding='utf-8') as f:
        return {'content': f.read()}
''',
    },
    'file_writer': {
        'name': '文件写入',
        'description': '写入文件内容',
        'tools': ['filesystem'],
        'code': '''
async def run(context, params):
    path = params.get('path')
    content = params.get('content', '')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    return {'status': 'written'}
''',
    },
    'web_search': {
        'name': '网络搜索',
        'description': '搜索互联网',
        'tools': ['http'],
        'code': '''
async def run(context, params):
    query = params.get('query', '')
    # TODO: 实现搜索逻辑
    return {'results': [], 'query': query}
''',
    },
    'shell_executor': {
        'name': 'Shell执行',
        'description': '执行Shell命令',
        'tools': ['shell'],
        'code': '''
async def run(context, params):
    command = params.get('command', '')
    result = subprocess.run(command, shell=True, capture_output=True, text=True)
    return {
        'stdout': result.stdout,
        'stderr': result.stderr,
        'returncode': result.returncode
    }
''',
    },
}

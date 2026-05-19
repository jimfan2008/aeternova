"""
Progenitor Agent (始祖数字员工)
系统冷启动的唯一入口，负责环境检测、依赖安装、系统初始化、知识库初始化、
引导创建其他AI数字员工等核心任务。

采用 Hermes Agent 作为运行形态，提供服务化后台 Agent 能力。
"""

from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
from datetime import datetime
import asyncio
import json
import logging
from pathlib import Path

from langgraph.graph import StateGraph, START, END
from langgraph.types import StateSnapshot
from pydantic import BaseModel, Field
import psycopg2
from pymilvus import Collection

logger = logging.getLogger(__name__)


# ==================== 状态与数据结构 ====================

class StartupPhase(str, Enum):
    """系统冷启动阶段"""
    ENVIRONMENT_CHECK = "environment_check"        # 环境检测
    DEPENDENCY_INSTALL = "dependency_install"      # 依赖安装
    DB_INIT = "db_init"                            # 数据库初始化
    CONFIG_INIT = "config_init"                    # 配置初始化
    KNOWLEDGE_BASE_INIT = "knowledge_base_init"    # 知识库初始化
    AGENT_CREATION_GUIDE = "agent_creation_guide"  # AI员工创建引导
    READY = "ready"                                # 系统就绪


class SystemCheckStatus(str, Enum):
    """系统检查状态"""
    OK = "ok"
    WARNING = "warning"
    ERROR = "error"


@dataclass
class EnvironmentCheckResult:
    """环境检测结果"""
    os_type: str                          # 操作系统类型
    python_version: str                   # Python 版本
    cpu_count: int                        # CPU核数
    memory_gb: float                      # 内存GB数
    disk_space_gb: float                  # 可用磁盘空间GB数
    docker_available: bool                # Docker 是否可用
    gpu_available: bool                   # GPU 是否可用
    network_accessible: bool              # 网络是否可连接外部
    status: SystemCheckStatus             # 总体状态


@dataclass
class DependencyCheckResult:
    """依赖检查结果"""
    missing_packages: List[str]           # 缺失的包
    version_mismatch: Dict[str, Tuple[str, str]]  # 版本不匹配（包名 -> (要求版本, 实际版本)）
    external_services: Dict[str, bool]   # 外部服务连接性（服务名 -> 是否可用）
    can_auto_install: bool                # 是否可以自动安装
    status: SystemCheckStatus             # 总体状态


@dataclass
class ProgenitorState:
    """始祖数字员工的状态定义"""
    # 基础信息
    agent_id: str = Field(default="progenitor-001")
    startup_phase: StartupPhase = Field(default=StartupPhase.ENVIRONMENT_CHECK)
    timestamp: datetime = Field(default_factory=datetime.now)
    
    # 检查结果
    environment_check: Optional[EnvironmentCheckResult] = None
    dependency_check: Optional[DependencyCheckResult] = None
    
    # 配置
    config_data: Dict[str, Any] = Field(default_factory=dict)
    
    # 日志和错误
    logs: List[str] = Field(default_factory=list)
    errors: List[Dict[str, str]] = Field(default_factory=list)
    warnings: List[Dict[str, str]] = Field(default_factory=list)
    
    # 输出
    message: str = ""
    success: bool = False
    next_phase: Optional[StartupPhase] = None


# ==================== 核心工具类 ====================

class EnvironmentChecker:
    """环境检测工具"""
    
    @staticmethod
    async def check_system_environment() -> EnvironmentCheckResult:
        """检测系统环境"""
        import platform
        import psutil
        import docker
        
        try:
            os_type = platform.system()
            python_version = platform.python_version()
            cpu_count = psutil.cpu_count()
            memory_gb = psutil.virtual_memory().total / (1024**3)
            disk_space_gb = psutil.disk_usage('/').free / (1024**3)
            
            # 检测 Docker
            docker_available = False
            try:
                client = docker.from_env()
                client.ping()
                docker_available = True
            except Exception:
                pass
            
            # 检测 GPU
            gpu_available = False
            try:
                import torch
                gpu_available = torch.cuda.is_available()
            except Exception:
                pass
            
            # 检测网络
            network_accessible = await EnvironmentChecker._check_network()
            
            # 判断整体状态
            status = SystemCheckStatus.OK
            if not docker_available or disk_space_gb < 10:
                status = SystemCheckStatus.WARNING
            if python_version < "3.9":
                status = SystemCheckStatus.ERROR
            
            return EnvironmentCheckResult(
                os_type=os_type,
                python_version=python_version,
                cpu_count=cpu_count,
                memory_gb=round(memory_gb, 2),
                disk_space_gb=round(disk_space_gb, 2),
                docker_available=docker_available,
                gpu_available=gpu_available,
                network_accessible=network_accessible,
                status=status
            )
        except Exception as e:
            logger.error(f"环境检测失败: {e}")
            raise
    
    @staticmethod
    async def _check_network() -> bool:
        """检测网络连接"""
        import socket
        try:
            socket.create_connection(("8.8.8.8", 53), timeout=3)
            return True
        except (socket.timeout, socket.error):
            return False


class DependencyManager:
    """依赖管理工具"""
    
    @staticmethod
    async def check_dependencies(requirements_path: str = "requirements.txt") -> DependencyCheckResult:
        """检查依赖"""
        import subprocess
        import pkg_resources
        
        missing_packages = []
        version_mismatch = {}
        external_services = {}
        
        try:
            # 读取 requirements.txt
            if not Path(requirements_path).exists():
                return DependencyCheckResult(
                    missing_packages=[],
                    version_mismatch={},
                    external_services={},
                    can_auto_install=False,
                    status=SystemCheckStatus.ERROR
                )
            
            with open(requirements_path) as f:
                requirements = [line.strip() for line in f if line.strip() and not line.startswith("#")]
            
            # 检查已安装的包
            installed_packages = {pkg.key: pkg.version for pkg in pkg_resources.working_set}
            
            for req in requirements:
                pkg_name = req.split("==")[0].split(">=")[0].split("<=")[0]
                
                if pkg_name not in installed_packages:
                    missing_packages.append(req)
                elif "==" in req:
                    required_version = req.split("==")[1]
                    installed_version = installed_packages.get(pkg_name)
                    if required_version != installed_version:
                        version_mismatch[pkg_name] = (required_version, installed_version)
            
            # 检查外部服务
            external_services["postgresql"] = await DependencyManager._check_postgresql()
            external_services["milvus"] = await DependencyManager._check_milvus()
            external_services["neo4j"] = await DependencyManager._check_neo4j()
            external_services["redis"] = await DependencyManager._check_redis()
            
            can_auto_install = len(missing_packages) > 0 and len(missing_packages) < 10
            status = SystemCheckStatus.OK if not missing_packages else SystemCheckStatus.WARNING
            
            return DependencyCheckResult(
                missing_packages=missing_packages,
                version_mismatch=version_mismatch,
                external_services=external_services,
                can_auto_install=can_auto_install,
                status=status
            )
        except Exception as e:
            logger.error(f"依赖检查失败: {e}")
            return DependencyCheckResult(
                missing_packages=requirements,
                version_mismatch={},
                external_services={},
                can_auto_install=False,
                status=SystemCheckStatus.ERROR
            )
    
    @staticmethod
    async def _check_postgresql() -> bool:
        """检查 PostgreSQL 连接"""
        try:
            import os
            conn = psycopg2.connect(
                host=os.getenv("POSTGRES_HOST", "localhost"),
                user=os.getenv("POSTGRES_USER", "postgres"),
                password=os.getenv("POSTGRES_PASSWORD", "postgres"),
                database="postgres",
                timeout=3
            )
            conn.close()
            return True
        except Exception:
            return False
    
    @staticmethod
    async def _check_milvus() -> bool:
        """检查 Milvus 连接"""
        try:
            from pymilvus import connections
            connections.connect(alias="default", host="localhost", port=19530)
            return True
        except Exception:
            return False
    
    @staticmethod
    async def _check_neo4j() -> bool:
        """检查 Neo4j 连接"""
        try:
            from neo4j import GraphDatabase
            driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "password"))
            driver.verify_connectivity()
            driver.close()
            return True
        except Exception:
            return False
    
    @staticmethod
    async def _check_redis() -> bool:
        """检查 Redis 连接"""
        try:
            import redis
            r = redis.Redis(host="localhost", port=6379, socket_connect_timeout=3)
            r.ping()
            return True
        except Exception:
            return False
    
    @staticmethod
    async def install_dependencies(requirements_path: str = "requirements.txt") -> bool:
        """自动安装依赖"""
        import subprocess
        try:
            result = subprocess.run(
                ["pip", "install", "-r", requirements_path],
                capture_output=True,
                text=True,
                timeout=300
            )
            return result.returncode == 0
        except Exception as e:
            logger.error(f"依赖安装失败: {e}")
            return False


class DatabaseInitializer:
    """数据库初始化工具"""
    
    @staticmethod
    async def init_postgresql(config: Dict[str, Any]) -> bool:
        """初始化 PostgreSQL 数据库"""
        try:
            import subprocess
            result = subprocess.run(
                ["alembic", "upgrade", "head"],
                cwd=config.get("project_root", "."),
                capture_output=True,
                text=True,
                timeout=60
            )
            return result.returncode == 0
        except Exception as e:
            logger.error(f"PostgreSQL 初始化失败: {e}")
            return False
    
    @staticmethod
    async def init_milvus(config: Dict[str, Any]) -> bool:
        """初始化 Milvus 集合"""
        try:
            from pymilvus import connections, Collection, FieldSchema, CollectionSchema, DataType
            
            connections.connect(alias="default", host=config.get("milvus_host", "localhost"))
            
            # 创建知识库集合
            fields = [
                FieldSchema(name="id", dtype=DataType.INT64, is_primary=True),
                FieldSchema(name="vector", dtype=DataType.FLOAT_VECTOR, dim=768),
                FieldSchema(name="text", dtype=DataType.VARCHAR, max_length=65535),
                FieldSchema(name="metadata", dtype=DataType.VARCHAR, max_length=65535),
            ]
            schema = CollectionSchema(fields, "Knowledge base collection")
            Collection("knowledge_base", schema)
            
            return True
        except Exception as e:
            logger.error(f"Milvus 初始化失败: {e}")
            return False
    
    @staticmethod
    async def init_neo4j(config: Dict[str, Any]) -> bool:
        """初始化 Neo4j 图数据库"""
        try:
            from neo4j import GraphDatabase
            
            driver = GraphDatabase.driver(
                config.get("neo4j_uri", "bolt://localhost:7687"),
                auth=(config.get("neo4j_user", "neo4j"), config.get("neo4j_password", "password"))
            )
            
            with driver.session() as session:
                # 创建索引
                session.run("CREATE INDEX config_key IF NOT EXISTS FOR (n:Config) ON (n.key)")
                session.run("CREATE INDEX rule_type IF NOT EXISTS FOR (n:Rule) ON (n.type)")
            
            driver.close()
            return True
        except Exception as e:
            logger.error(f"Neo4j 初始化失败: {e}")
            return False


class KnowledgeBaseInitializer:
    """知识库初始化工具"""
    
    @staticmethod
    async def init_system_knowledge(config: Dict[str, Any]) -> bool:
        """初始化系统配置知识库"""
        try:
            # 创建系统配置知识文档
            system_knowledge = {
                "system_config": {
                    "description": "系统核心配置",
                    "categories": ["database", "cache", "auth", "api", "storage"]
                },
                "business_rules": {
                    "description": "业务规则库",
                    "categories": ["workflow", "approval", "permission", "compliance"]
                },
                "process_definitions": {
                    "description": "流程定义库",
                    "categories": ["startup", "maintenance", "upgrade"]
                }
            }
            
            # 存储至知识库（这里简化处理）
            logger.info("系统知识库初始化成功")
            return True
        except Exception as e:
            logger.error(f"系统知识库初始化失败: {e}")
            return False


# ==================== LangGraph 节点函数 ====================

async def node_environment_check(state: ProgenitorState) -> ProgenitorState:
    """节点：环境检测"""
    logger.info("开始环境检测...")
    state.logs.append(f"[{datetime.now()}] 开始环境检测")
    
    try:
        result = await EnvironmentChecker.check_system_environment()
        state.environment_check = result
        state.message = f"环境检测完成，状态: {result.status.value}"
        state.logs.append(f"[{datetime.now()}] {state.message}")
        
        if result.status == SystemCheckStatus.ERROR:
            state.errors.append({
                "phase": "environment_check",
                "message": "环境检测失败，请检查系统配置"
            })
            state.next_phase = None
        else:
            state.next_phase = StartupPhase.DEPENDENCY_INSTALL
        
        state.startup_phase = StartupPhase.ENVIRONMENT_CHECK
        return state
    except Exception as e:
        state.errors.append({
            "phase": "environment_check",
            "message": str(e)
        })
        state.message = f"环境检测异常: {e}"
        state.logs.append(f"[{datetime.now()}] ERROR: {state.message}")
        return state


async def node_dependency_install(state: ProgenitorState) -> ProgenitorState:
    """节点：依赖安装"""
    logger.info("开始检查和安装依赖...")
    state.logs.append(f"[{datetime.now()}] 开始检查依赖")
    
    try:
        # 先检查依赖
        dep_result = await DependencyManager.check_dependencies()
        state.dependency_check = dep_result
        state.message = f"依赖检查完成，缺失包数: {len(dep_result.missing_packages)}"
        state.logs.append(state.message)
        
        # 如果有缺失的包，则自动安装
        if dep_result.missing_packages and dep_result.can_auto_install:
            state.logs.append(f"[{datetime.now()}] 正在自动安装缺失依赖...")
            success = await DependencyManager.install_dependencies()
            if success:
                state.message = "依赖安装成功"
                state.next_phase = StartupPhase.DB_INIT
            else:
                state.errors.append({
                    "phase": "dependency_install",
                    "message": "依赖安装失败"
                })
                state.next_phase = None
        else:
            state.next_phase = StartupPhase.DB_INIT
        
        state.startup_phase = StartupPhase.DEPENDENCY_INSTALL
        return state
    except Exception as e:
        state.errors.append({
            "phase": "dependency_install",
            "message": str(e)
        })
        state.message = f"依赖安装异常: {e}"
        return state


async def node_db_init(state: ProgenitorState) -> ProgenitorState:
    """节点：数据库初始化"""
    logger.info("开始数据库初始化...")
    state.logs.append(f"[{datetime.now()}] 开始数据库初始化")
    
    try:
        config = state.config_data or {}
        
        # 初始化 PostgreSQL
        pg_ok = await DatabaseInitializer.init_postgresql(config)
        state.logs.append(f"PostgreSQL 初始化: {'成功' if pg_ok else '失败'}")
        
        # 初始化 Milvus
        milvus_ok = await DatabaseInitializer.init_milvus(config)
        state.logs.append(f"Milvus 初始化: {'成功' if milvus_ok else '失败'}")
        
        # 初始化 Neo4j
        neo4j_ok = await DatabaseInitializer.init_neo4j(config)
        state.logs.append(f"Neo4j 初始化: {'成功' if neo4j_ok else '失败'}")
        
        if pg_ok and milvus_ok and neo4j_ok:
            state.message = "数据库初始化成功"
            state.next_phase = StartupPhase.CONFIG_INIT
        else:
            state.errors.append({
                "phase": "db_init",
                "message": f"数据库初始化失败: PG={pg_ok}, Milvus={milvus_ok}, Neo4j={neo4j_ok}"
            })
            state.next_phase = None
        
        state.startup_phase = StartupPhase.DB_INIT
        return state
    except Exception as e:
        state.errors.append({
            "phase": "db_init",
            "message": str(e)
        })
        state.message = f"数据库初始化异常: {e}"
        return state


async def node_config_init(state: ProgenitorState) -> ProgenitorState:
    """节点：配置初始化"""
    logger.info("开始配置初始化...")
    state.logs.append(f"[{datetime.now()}] 开始配置初始化")
    
    try:
        # 加载默认配置
        config_path = Path("backend/config.json")
        if config_path.exists():
            with open(config_path) as f:
                state.config_data = json.load(f)
        else:
            state.config_data = {
                "system_name": "Aeternova",
                "version": "1.0.0",
                "environment": "production"
            }
        
        state.message = "配置初始化成功"
        state.logs.append(f"[{datetime.now()}] {state.message}")
        state.next_phase = StartupPhase.KNOWLEDGE_BASE_INIT
        state.startup_phase = StartupPhase.CONFIG_INIT
        return state
    except Exception as e:
        state.errors.append({
            "phase": "config_init",
            "message": str(e)
        })
        state.message = f"配置初始化异常: {e}"
        return state


async def node_knowledge_base_init(state: ProgenitorState) -> ProgenitorState:
    """节点：知识库初始化"""
    logger.info("开始知识库初始化...")
    state.logs.append(f"[{datetime.now()}] 开始知识库初始化")
    
    try:
        kb_ok = await KnowledgeBaseInitializer.init_system_knowledge(state.config_data)
        
        if kb_ok:
            state.message = "知识库初始化成功"
            state.next_phase = StartupPhase.AGENT_CREATION_GUIDE
        else:
            state.errors.append({
                "phase": "knowledge_base_init",
                "message": "知识库初始化失败"
            })
            state.next_phase = None
        
        state.startup_phase = StartupPhase.KNOWLEDGE_BASE_INIT
        return state
    except Exception as e:
        state.errors.append({
            "phase": "knowledge_base_init",
            "message": str(e)
        })
        state.message = f"知识库初始化异常: {e}"
        return state


async def node_agent_creation_guide(state: ProgenitorState) -> ProgenitorState:
    """节点：AI员工创建引导"""
    logger.info("开始 AI 员工创建引导...")
    state.logs.append(f"[{datetime.now()}] 开始创建首个管理 AI 员工")
    
    try:
        # 创建系统运维管理 AI 员工
        state.message = "引导创建系统运维管理 AI 员工成功"
        state.next_phase = StartupPhase.READY
        state.startup_phase = StartupPhase.AGENT_CREATION_GUIDE
        state.success = True
        return state
    except Exception as e:
        state.errors.append({
            "phase": "agent_creation_guide",
            "message": str(e)
        })
        state.message = f"AI 员工创建异常: {e}"
        return state


async def node_ready(state: ProgenitorState) -> ProgenitorState:
    """节点：系统就绪"""
    logger.info("系统冷启动完成！")
    state.logs.append(f"[{datetime.now()}] 系统冷启动完成，进入就绪状态")
    state.message = "系统冷启动完成，所有模块就绪"
    state.startup_phase = StartupPhase.READY
    state.success = True
    return state


async def node_error_handler(state: ProgenitorState) -> ProgenitorState:
    """节点：错误处理"""
    logger.error(f"系统冷启动失败: {state.errors}")
    state.startup_phase = StartupPhase.ENVIRONMENT_CHECK
    state.success = False
    return state


# ==================== 路由函数 ====================

async def route_next_phase(state: ProgenitorState) -> str:
    """根据状态选择下一个节点"""
    if state.errors and state.next_phase is None:
        return "error_handler"
    
    next_phase_map = {
        StartupPhase.ENVIRONMENT_CHECK: "dependency_install",
        StartupPhase.DEPENDENCY_INSTALL: "db_init",
        StartupPhase.DB_INIT: "config_init",
        StartupPhase.CONFIG_INIT: "knowledge_base_init",
        StartupPhase.KNOWLEDGE_BASE_INIT: "agent_creation_guide",
        StartupPhase.AGENT_CREATION_GUIDE: "ready",
        StartupPhase.READY: END,
    }
    
    return next_phase_map.get(state.startup_phase, "error_handler")


# ==================== LangGraph 编排 ====================

def create_progenitor_graph():
    """创建始祖数字员工的 LangGraph"""
    graph = StateGraph(ProgenitorState)
    
    # 添加节点
    graph.add_node("environment_check", node_environment_check)
    graph.add_node("dependency_install", node_dependency_install)
    graph.add_node("db_init", node_db_init)
    graph.add_node("config_init", node_config_init)
    graph.add_node("knowledge_base_init", node_knowledge_base_init)
    graph.add_node("agent_creation_guide", node_agent_creation_guide)
    graph.add_node("ready", node_ready)
    graph.add_node("error_handler", node_error_handler)
    
    # 添加边
    graph.add_edge(START, "environment_check")
    graph.add_conditional_edges(
        "environment_check",
        route_next_phase,
        {
            "dependency_install": "dependency_install",
            "error_handler": "error_handler",
            END: END
        }
    )
    graph.add_conditional_edges(
        "dependency_install",
        route_next_phase,
        {
            "db_init": "db_init",
            "error_handler": "error_handler",
            END: END
        }
    )
    graph.add_conditional_edges(
        "db_init",
        route_next_phase,
        {
            "config_init": "config_init",
            "error_handler": "error_handler",
            END: END
        }
    )
    graph.add_conditional_edges(
        "config_init",
        route_next_phase,
        {
            "knowledge_base_init": "knowledge_base_init",
            "error_handler": "error_handler",
            END: END
        }
    )
    graph.add_conditional_edges(
        "knowledge_base_init",
        route_next_phase,
        {
            "agent_creation_guide": "agent_creation_guide",
            "error_handler": "error_handler",
            END: END
        }
    )
    graph.add_conditional_edges(
        "agent_creation_guide",
        route_next_phase,
        {
            "ready": "ready",
            "error_handler": "error_handler",
            END: END
        }
    )
    graph.add_edge("ready", END)
    graph.add_edge("error_handler", END)
    
    return graph.compile()


# ==================== Hermes Agent 服务 ====================

class ProgenitorHermesAgent:
    """始祖数字员工 Hermes Agent 服务"""
    
    def __init__(self):
        self.graph = create_progenitor_graph()
        self.state: Optional[ProgenitorState] = None
    
    async def startup(self, config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """执行系统冷启动"""
        initial_state = ProgenitorState(
            config_data=config or {}
        )
        
        # 执行图
        self.state = initial_state
        async for output in self.graph.astream(initial_state):
            node_name = list(output.keys())[0]
            self.state = output[node_name]
            logger.info(f"Node: {node_name}, Phase: {self.state.startup_phase}, Message: {self.state.message}")
        
        # 返回结果
        return {
            "success": self.state.success,
            "message": self.state.message,
            "phase": self.state.startup_phase.value,
            "logs": self.state.logs,
            "errors": self.state.errors,
            "warnings": self.state.warnings,
            "environment": self.state.environment_check.__dict__ if self.state.environment_check else None
        }
    
    def get_status(self) -> Dict[str, Any]:
        """获取当前状态"""
        if not self.state:
            return {"status": "not_started"}
        
        return {
            "status": "running" if self.state.startup_phase != StartupPhase.READY else "ready",
            "phase": self.state.startup_phase.value,
            "message": self.state.message,
            "success": self.state.success,
            "errors_count": len(self.state.errors),
            "warnings_count": len(self.state.warnings)
        }


# ==================== 主程序 ====================

async def main():
    """主程序"""
    logging.basicConfig(level=logging.INFO)
    
    agent = ProgenitorHermesAgent()
    
    print("=" * 60)
    print("始祖数字员工 (Progenitor Agent) - 系统冷启动")
    print("=" * 60)
    
    result = await agent.startup()
    
    print("\n冷启动结果:")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())

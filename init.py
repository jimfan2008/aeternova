#!/usr/bin/env python3

"""
Aeternova 系统初始化脚本
一键初始化整个 Aeternova 系统，包括所有依赖和配置
"""

import os
import sys
import json
import asyncio
import subprocess
import logging
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime

# ==================== 日志配置 ====================

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s: %(message)s',
    handlers=[
        logging.FileHandler('aeternova_init.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


# ==================== 初始化步骤 ====================

class AeternoveInitializer:
    """Aeternova 系统初始化器"""
    
    def __init__(self, project_root: Optional[str] = None):
        self.project_root = Path(project_root or '.')
        self.backend_dir = self.project_root / 'backend'
        self.frontend_dir = self.project_root / 'frontend'
        self.start_time = datetime.now()
    
    async def initialize(self) -> bool:
        """执行完整初始化"""
        logger.info("=" * 60)
        logger.info("Aeternova 系统初始化开始")
        logger.info("=" * 60)
        
        try:
            # 1. 环境检查
            if not await self._check_environment():
                logger.error("环境检查失败")
                return False
            
            # 2. 后端初始化
            if not await self._init_backend():
                logger.error("后端初始化失败")
                return False
            
            # 3. 前端初始化
            if not await self._init_frontend():
                logger.error("前端初始化失败")
                return False
            
            # 4. 数据库初始化
            if not await self._init_database():
                logger.error("数据库初始化失败")
                return False
            
            # 5. 配置验证
            if not await self._validate_config():
                logger.error("配置验证失败")
                return False
            
            duration = (datetime.now() - self.start_time).total_seconds()
            logger.info("=" * 60)
            logger.info(f"✓ 系统初始化完成 (耗时 {duration:.1f}s)")
            logger.info("=" * 60)
            logger.info("后续步骤:")
            logger.info("1. 启动服务: docker-compose -f docker-compose.progenitor.yml up -d")
            logger.info("2. 访问页面: http://localhost:3000/startup")
            logger.info("3. 查看文档: backend/progenitor/README.md")
            logger.info("=" * 60)
            
            return True
        
        except Exception as e:
            logger.error(f"初始化失败: {e}", exc_info=True)
            return False
    
    async def _check_environment(self) -> bool:
        """检查系统环境"""
        logger.info("[1/5] 检查系统环境...")
        
        try:
            import platform
            import psutil
            
            logger.info(f"  操作系统: {platform.system()} {platform.release()}")
            logger.info(f"  Python: {platform.python_version()}")
            logger.info(f"  CPU: {psutil.cpu_count()} 核")
            logger.info(f"  内存: {psutil.virtual_memory().total / (1024**3):.1f} GB")
            logger.info(f"  磁盘: {psutil.disk_usage('/').free / (1024**3):.1f} GB 可用")
            
            # 检查 Python 版本
            if sys.version_info < (3, 9):
                logger.error("✗ Python 版本必须 >= 3.9")
                return False
            
            # 检查磁盘空间
            if psutil.disk_usage('/').free < (5 * 1024**3):
                logger.warning("⚠ 可用磁盘空间 < 5GB，可能无法启动所有服务")
            
            logger.info("✓ 环境检查通过")
            return True
        
        except Exception as e:
            logger.error(f"✗ 环境检查失败: {e}")
            return False
    
    async def _init_backend(self) -> bool:
        """初始化后端环境"""
        logger.info("[2/5] 初始化后端环境...")
        
        try:
            # 检查后端目录
            if not self.backend_dir.exists():
                logger.error(f"✗ 后端目录不存在: {self.backend_dir}")
                return False
            
            # 检查 requirements.txt
            req_file = self.backend_dir / 'requirements.txt'
            if req_file.exists():
                logger.info("  安装 Python 依赖...")
                result = subprocess.run(
                    [sys.executable, '-m', 'pip', 'install', '-q', '-r', str(req_file)],
                    capture_output=True,
                    timeout=300
                )
                if result.returncode != 0:
                    logger.warning(f"  ⚠ 依赖安装可能有失败，但继续...")
                    logger.debug(result.stderr.decode())
                else:
                    logger.info("  ✓ Python 依赖安装完成")
            
            logger.info("✓ 后端初始化完成")
            return True
        
        except Exception as e:
            logger.error(f"✗ 后端初始化失败: {e}")
            return False
    
    async def _init_frontend(self) -> bool:
        """初始化前端环境"""
        logger.info("[3/5] 初始化前端环境...")
        
        try:
            if not self.frontend_dir.exists():
                logger.error(f"✗ 前端目录不存在: {self.frontend_dir}")
                return False
            
            # 检查 package.json
            pkg_file = self.frontend_dir / 'package.json'
            if pkg_file.exists():
                logger.info("  检查 Node.js...")
                result = subprocess.run(['node', '--version'], capture_output=True)
                if result.returncode != 0:
                    logger.warning("  ⚠ Node.js 未安装或不在 PATH 中")
                    logger.info("  请手动运行: cd frontend && npm install")
                else:
                    logger.info(f"  Node.js: {result.stdout.decode().strip()}")
                    logger.info("  安装前端依赖...")
                    result = subprocess.run(
                        ['npm', 'install', '--legacy-peer-deps'],
                        cwd=self.frontend_dir,
                        capture_output=True,
                        timeout=300
                    )
                    if result.returncode != 0:
                        logger.warning("  ⚠ 前端依赖安装可能有失败")
                        logger.debug(result.stderr.decode())
            
            logger.info("✓ 前端初始化完成")
            return True
        
        except Exception as e:
            logger.error(f"✗ 前端初始化失败: {e}")
            return False
    
    async def _init_database(self) -> bool:
        """初始化数据库"""
        logger.info("[4/5] 初始化数据库...")
        
        try:
            # 检查配置文件
            config_file = self.backend_dir / 'config.json'
            if not config_file.exists():
                logger.error(f"✗ 配置文件不存在: {config_file}")
                return False
            
            with open(config_file) as f:
                config = json.load(f)
                logger.info(f"  系统: {config['system_name']} v{config['version']}")
                logger.info(f"  环境: {config['environment']}")
                logger.info(f"  数据库: PostgreSQL, MongoDB, Redis")
                logger.info(f"  知识库: Milvus, Neo4j")
            
            # 建议使用 Docker Compose 启动数据库
            logger.info("  💡 建议使用 Docker Compose 启动数据库服务:")
            logger.info("     docker-compose -f docker-compose.progenitor.yml up -d")
            
            logger.info("✓ 数据库配置检查完成")
            return True
        
        except Exception as e:
            logger.error(f"✗ 数据库初始化失败: {e}")
            return False
    
    async def _validate_config(self) -> bool:
        """验证系统配置"""
        logger.info("[5/5] 验证系统配置...")
        
        try:
            # 检查关键文件
            required_files = [
                self.backend_dir / 'config.json',
                self.backend_dir / 'requirements.txt',
                self.frontend_dir / 'package.json',
                self.project_root / 'docker-compose.progenitor.yml'
            ]
            
            for file in required_files:
                if file.exists():
                    logger.info(f"  ✓ {file.relative_to(self.project_root)}")
                else:
                    logger.warning(f"  ⚠ {file.relative_to(self.project_root)} (缺失)")
            
            logger.info("✓ 配置验证完成")
            return True
        
        except Exception as e:
            logger.error(f"✗ 配置验证失败: {e}")
            return False


# ==================== 主程序 ====================

async def main():
    """主程序"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Aeternova 系统初始化工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  # 默认初始化
  python init.py
  
  # 指定项目路径
  python init.py --project-root /opt/aeternova
        '''
    )
    parser.add_argument(
        '--project-root',
        default='.',
        help='项目根目录 (默认: 当前目录)'
    )
    
    args = parser.parse_args()
    
    initializer = AeternoveInitializer(args.project_root)
    success = await initializer.initialize()
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("\n初始化被中止")
        sys.exit(1)
    except Exception as e:
        logger.error(f"未处理的异常: {e}", exc_info=True)
        sys.exit(1)

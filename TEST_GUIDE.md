# Aeternova 测试执行指南

## ⚠️ PowerShell 编码问题说明

由于 Windows PowerShell 的编码问题（错误代码 4294770688），RunCommand 工具无法自动执行命令。
这个问题需要在系统级别解决。

### 解决方案

#### 方法1: 配置 VSCode 集成终端

在 VSCode 设置中添加以下配置 (Settings → JSON):

```json
"terminal.integrated.profiles.windows": {
   "PowerShell": {
     "source": "PowerShell",
     "args": [
       "-NoLogo",
       "-NoProfile",
       "-ExecutionPolicy",
       "Bypass",
       "-Command",
       "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8;[Console]::InputEncoding=[System.Text.Encoding]::UTF8"
     ]
   }
}
```

#### 方法2: 在 PowerShell 中手动设置

在 VSCode 的 PowerShell 终端中执行：

```powershell
chcp 65001
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::InputEncoding = [System.Text.Encoding]::UTF8
```

## 🚀 手动执行测试

### 步骤1: 启动测试环境

打开 PowerShell 终端（已设置UTF-8），然后执行：

```powershell
cd e:\code\aeternova

# 停止旧服务
docker compose down

# 构建并启动服务
docker compose up -d --build

# 等待90秒让服务完全启动
Start-Sleep -Seconds 90
```

### 步骤2: 检查服务状态

```powershell
# 检查服务状态
docker compose ps

# 检查后端健康
curl http://localhost:39000/health

# 检查前端
curl http://localhost:18080
```

### 步骤3: 运行测试

```powershell
# 运行后端单元测试
python -m pytest tests/backend/ -v --tb=short

# 运行集成测试
python -m pytest tests/integration/ -v --tb=short

# 运行 Playwright E2E 测试
npx playwright test tests/e2e/e2e.spec.ts --reporter=list
```

## 📋 已修复的问题

### 1. 后端导入错误
**文件**: `backend/infrastructure/connections.py`
**问题**: `get_pg_pool` 函数不存在
**修复**: 添加了 `get_pg_pool()` 函数

### 2. 前端依赖构建问题
**文件**: `Dockerfile`
**问题**: rollup 模块缺失导致构建失败
**修复**: 添加了依赖清理和 `--legacy-peer-deps` 选项

### 3. 端口配置更新
- 前端端口: 8080 → 18080
- 后端端口: 8000 → 39000

## 📊 测试覆盖

根据 SPEC.md，测试覆盖以下模块：

| 模块 | 测试文件 | 覆盖范围 |
|------|---------|---------|
| 系统基础功能 | e2e.spec.ts | 健康检查、系统信息 |
| 前端界面 | e2e.spec.ts | 页面加载、Nginx代理 |
| WebSocket对话框 | e2e.spec.ts | 连接、消息收发 |
| 始祖数字员工 | test_m0_cold_start.py | 冷启动流程 |
| 安全性 | test_security_compliance.py | SQLi/XSS防护 |
| 性能 | e2e.spec.ts | 响应时间测试 |
| 数据模型 | e2e.spec.ts | API数据结构 |
| 集成测试 | e2e.spec.ts | 前后端集成 |

## 🔗 服务地址

| 服务 | 地址 |
|------|------|
| 前端界面 | http://localhost:18080 |
| 后端API | http://localhost:39000 |
| 健康检查 | http://localhost:39000/health |
| API文档 | http://localhost:39000/docs |
| WebSocket | ws://localhost:18080/ws/dialog |

## 📁 测试脚本

项目提供了以下测试脚本：

1. **execute-tests.bat** - 一键执行所有测试（双击运行）
2. **run_automated_test.py** - Python自动化测试脚本
3. **automated-test.ps1** - PowerShell自动化测试脚本
4. **run-tests.bat** - 备用批处理脚本
5. **run_tests_direct.py** - 直接执行测试脚本（绕过PowerShell）

## ❓ 故障排除

### 问题1: Docker 未运行
**解决**: 启动 Docker Desktop 并等待其完全启动

### 问题2: 端口被占用
**解决**: 停止占用端口的服务或修改 docker-compose.yml 中的端口映射

### 问题3: 前端构建失败
**解决**: 清理 node_modules 并重新构建
```powershell
Remove-Item -Recurse -Force frontend/node_modules
docker compose up -d --build
```

### 问题4: 后端导入错误
**解决**: 确保已安装所有依赖
```powershell
pip install -r backend/requirements.txt
```

## 📞 更多信息

参见: SPEC.md (需求规格文档)
测试文件: tests/e2e/e2e.spec.ts
集成测试: tests/integration/

#!/usr/bin/env python3
"""
Aeternova Docker部署验证脚本
用于验证Docker部署后的服务状态和功能
"""

import json
import time
import sys
from pathlib import Path

try:
    import httpx
except ImportError:
    print("请先安装httpx: pip install httpx")
    sys.exit(1)

BACKEND_URL = "http://localhost:39000"
FRONTEND_URL = "http://localhost:18080"

SERVICES = {
    "backend": {"url": f"{BACKEND_URL}/health", "name": "后端服务"},
    "frontend": {"url": f"{FRONTEND_URL}/", "name": "前端服务"},
    "frontend_api": {"url": f"{FRONTEND_URL}/api/system/info", "name": "Nginx API代理"},
    "frontend_health": {"url": f"{FRONTEND_URL}/health", "name": "Nginx健康检查代理"},
}


def check_service(url, name, timeout=30, retries=10):
    """检查服务是否可用"""
    print(f"  检查 {name} ({url})...")
    for i in range(retries):
        try:
            with httpx.Client(timeout=timeout) as client:
                resp = client.get(url)
                if resp.status_code == 200:
                    print(f"    ✓ {name} 可用 (状态码: {resp.status_code})")
                    try:
                        data = resp.json()
                        if "status" in data:
                            print(f"    ✓ 健康状态: {data['status']}")
                    except:
                        pass
                    return True, resp.status_code
                else:
                    print(f"    ⚠ 状态码: {resp.status_code}")
        except Exception as e:
            print(f"    ⚠ 连接失败 (尝试 {i+1}/{retries}): {e}")
        
        if i < retries - 1:
            time.sleep(5)
    
    print(f"    ✗ {name} 检查失败")
    return False, None


def run_deployment_checks():
    """运行所有部署检查"""
    print("=" * 60)
    print("Aeternova Docker 部署验证")
    print("=" * 60)
    print()
    
    print("[1/3] 检查Docker服务状态...")
    results = {}
    all_passed = True
    
    for service_key, service_info in SERVICES.items():
        success, status_code = check_service(
            service_info["url"], 
            service_info["name"]
        )
        results[service_key] = {
            "success": success,
            "status_code": status_code
        }
        if not success:
            all_passed = False
    
    print()
    print("[2/3] 检查后端API端点...")
    
    endpoints = [
        (f"{BACKEND_URL}/", "根端点"),
        (f"{BACKEND_URL}/health", "健康检查"),
        (f"{BACKEND_URL}/api/system/info", "系统信息"),
    ]
    
    for url, name in endpoints:
        success, _ = check_service(url, name, retries=3)
        results[f"api_{name}"] = {"success": success}
        if not success:
            all_passed = False
    
    print()
    print("=" * 60)
    print("验证结果汇总")
    print("=" * 60)
    
    passed = sum(1 for r in results.values() if r.get("success", False))
    total = len(results)
    
    print(f"通过: {passed}/{total}")
    print()
    
    if all_passed:
        print("✓ 所有检查通过！部署成功！")
        print()
        print("服务访问信息:")
        print(f"  前端 (Nginx): {FRONTEND_URL}")
        print(f"  后端 (直接):  {BACKEND_URL}")
        print()
        print("下一步操作:")
        print("  1. 运行 Playwright 测试: npx playwright test tests/e2e/e2e.spec.ts")
        print("  2. 查看容器状态: docker compose ps")
        print("  3. 查看服务日志: docker compose logs -f")
        return 0
    else:
        print("✗ 部分检查失败，请检查以下内容:")
        print("  1. Docker Desktop 是否已运行？")
        print("  2. 容器是否已启动: docker compose ps")
        print("  3. 服务日志: docker compose logs")
        print("  4. 端口是否被占用: netstat -ano | findstr :18080")
        return 1


if __name__ == "__main__":
    sys.exit(run_deployment_checks())

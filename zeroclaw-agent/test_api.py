"""
测试数字员工 HTTP API
"""

import requests
import json

# API 地址
BASE_URL = "http://localhost:8081"

def test_health():
    """测试健康检查"""
    print("="*60)
    print("🧪 测试 1: 健康检查")
    print("="*60)
    
    response = requests.get(f"{BASE_URL}/health")
    print(f"状态码: {response.status_code}")
    print(f"响应: {response.json()}")
    print()

def test_chat():
    """测试对话"""
    print("="*60)
    print("🧪 测试 2: 对话功能")
    print("="*60)
    
    messages = [
        "你好！你叫什么名字？",
        "你是谁？",
        "我最喜欢的编程语言是Python",
        "帮我搜索一下今天的天气"
    ]
    
    for msg in messages:
        print(f"\n👤 用户: {msg}")
        
        response = requests.post(
            f"{BASE_URL}/chat",
            json={"message": msg}
        )
        
        data = response.json()
        print(f"🤖 {data['agent_name']}: {data['message']}")
    
    print()

def test_stats():
    """测试统计"""
    print("="*60)
    print("🧪 测试 3: 统计信息")
    print("="*60)
    
    response = requests.get(f"{BASE_URL}/stats")
    stats = response.json()
    
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    print()

def test_root():
    """测试根端点"""
    print("="*60)
    print("🧪 测试 4: 根端点")
    print("="*60)
    
    response = requests.get(f"{BASE_URL}/")
    print(f"响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    print()

if __name__ == "__main__":
    print("\n" + "="*60)
    print("🚀 数字员工 API 测试")
    print("="*60 + "\n")
    
    try:
        test_health()
        test_root()
        test_chat()
        test_stats()
        
        print("\n" + "="*60)
        print("✅ 所有测试完成！")
        print("="*60)
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")

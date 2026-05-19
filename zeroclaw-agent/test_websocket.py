"""
测试数字员工 WebSocket 对话
"""

import asyncio
import json
from websockets.client import connect

async def test_agent_chat():
    print("🤖 连接数字员工 test-agent-001...")
    
    # 注意：这里需要容器暴露端口
    # 目前我们通过 Docker exec 来测试
    uri = "ws://localhost:8080/chat"
    
    try:
        async with connect(uri) as websocket:
            print("✅ 已连接！")
            
            # 发送欢迎消息
            await websocket.send(json.dumps({
                "type": "chat",
                "message": "你好！"
            }))
            
            # 接收响应
            response = await websocket.recv()
            data = json.loads(response)
            print(f"\n📨 收到响应:")
            print(f"类型: {data.get('type')}")
            print(f"消息: {data.get('content')}")
            print(f"智能体: {data.get('agent_name')}")
            
    except Exception as e:
        print(f"❌ 连接失败: {e}")
        print("\n提示：容器需要启动 WebSocket 服务器")
        print("当前通过 Docker exec 进行测试...")

if __name__ == "__main__":
    asyncio.run(test_agent_chat())

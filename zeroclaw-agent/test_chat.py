"""
测试数字员工对话
"""

import asyncio
import sys
sys.path.insert(0, '/app')

from agent_runtime import SimpleAgentRuntime

async def test():
    runtime = SimpleAgentRuntime()
    
    print("="*60)
    print("🧪 数字员工对话测试")
    print("="*60)
    
    messages = [
        '你好！今天天气怎么样？',
        '帮我写一个Python函数计算斐波那契数列',
        '我最喜欢的编程语言是Python'
    ]
    
    for msg in messages:
        print(f'\n👤 用户: {msg}')
        response = runtime.think(msg)
        print(f'🤖 {runtime.agent_name}: {response}')
    
    print('\n' + "="*60)
    print('📊 智能体统计')
    print("="*60)
    stats = runtime.get_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")

if __name__ == "__main__":
    asyncio.run(test())

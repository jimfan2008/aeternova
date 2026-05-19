"""
Aeternova 智能体运行时
支持 WebSocket 实时对话的智能体容器
"""

import asyncio
import json
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
import uvicorn

# 配置
AGENT_ID = Path("/data").joinpath("agent_id").read_text().strip() if Path("/data/agent_id").exists() else "default"
AGENT_NAME = Path("/app").joinpath("name.txt").read_text().strip() if Path("/app/name.txt").exists() else "数字员工"
MEMORY_PATH = Path("/data/memory")
SKILLS_PATH = Path("/data/skills")
WORKSPACE_PATH = Path("/workspace")

# 初始化目录
MEMORY_PATH.mkdir(parents=True, exist_ok=True)
SKILLS_PATH.mkdir(parents=True, exist_ok=True)
WORKSPACE_PATH.mkdir(parents=True, exist_ok=True)

@dataclass
class Memory:
    id: str
    content: str
    category: str
    importance: float
    embedding: Optional[List[float]]
    access_count: int
    created_at: str

class SimpleAgentRuntime:
    def __init__(self):
        self.agent_id = AGENT_ID
        self.agent_name = AGENT_NAME
        self.memory_db = MEMORY_PATH / "conversations.db"
        self.init_memory_db()
        self.conversation_history: List[Dict[str, str]] = []
    
    def init_memory_db(self):
        """初始化记忆数据库"""
        conn = sqlite3.connect(str(self.memory_db))
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id TEXT PRIMARY KEY,
                content TEXT NOT NULL,
                category TEXT DEFAULT 'general',
                importance REAL DEFAULT 0.5,
                embedding TEXT,
                access_count INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        conn.close()
    
    def add_memory(self, content: str, category: str = "conversation", importance: float = 0.5):
        """添加记忆"""
        memory = Memory(
            id=str(uuid.uuid4()),
            content=content,
            category=category,
            importance=importance,
            embedding=self.generate_embedding(content),
            access_count=0,
            created_at=datetime.now().isoformat()
        )
        
        conn = sqlite3.connect(str(self.memory_db))
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO memories (id, content, category, importance, embedding, access_count, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (memory.id, memory.content, memory.category, memory.importance, 
              json.dumps(memory.embedding), memory.access_count, memory.created_at))
        conn.commit()
        conn.close()
        
        return memory
    
    def search_memories(self, query: str, limit: int = 5) -> List[Memory]:
        """搜索相关记忆"""
        query_embedding = self.generate_embedding(query)
        
        conn = sqlite3.connect(str(self.memory_db))
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, content, category, importance, embedding, access_count, created_at
            FROM memories
            ORDER BY importance DESC
            LIMIT ?
        """, (limit * 2,))
        
        rows = cursor.fetchall()
        conn.close()
        
        memories = []
        for row in rows:
            embedding = json.loads(row[4]) if row[4] else None
            memory = Memory(
                id=row[0], content=row[1], category=row[2],
                importance=row[3], embedding=embedding,
                access_count=row[5], created_at=row[6]
            )
            
            # 计算相似度
            if embedding:
                similarity = self.cosine_similarity(query_embedding, embedding)
                memory.importance = similarity
            
            memories.append(memory)
        
        # 排序并返回前N个
        memories.sort(key=lambda m: m.importance, reverse=True)
        return memories[:limit]
    
    def generate_embedding(self, text: str) -> List[float]:
        """生成简单的文本嵌入向量"""
        vector = [0.0] * 128
        for i, char in enumerate(text[:128]):
            vector[i % 128] += ord(char) / 255.0
        
        norm = sum(v * v for v in vector) ** 0.5
        if norm > 0:
            vector = [v / norm for v in vector]
        
        return vector
    
    def cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """计算余弦相似度"""
        dot = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = sum(a * a for a in vec1) ** 0.5
        norm2 = sum(a * a for a in vec2) ** 0.5
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot / (norm1 * norm2)
    
    def think(self, user_message: str) -> str:
        """思考和生成响应"""
        memories = self.search_memories(user_message, limit=3)
        
        context = f"你是{self.agent_name}，一个智能数字员工。\n"
        
        if memories:
            context += "\n相关记忆：\n"
            for mem in memories:
                context += f"- {mem.content}\n"
        
        if self.conversation_history:
            context += "\n对话历史：\n"
            for msg in self.conversation_history[-5:]:
                context += f"用户: {msg['user']}\n"
                context += f"{self.agent_name}: {msg['assistant']}\n"
        
        response = self.generate_response(user_message, context, memories)
        
        # 保存对话
        self.add_memory(f"用户: {user_message}", category="conversation", importance=0.7)
        self.add_memory(f"{self.agent_name}: {response}", category="conversation", importance=0.7)
        
        self.conversation_history.append({
            "user": user_message,
            "assistant": response
        })
        
        if len(self.conversation_history) > 20:
            self.conversation_history = self.conversation_history[-20:]
        
        return response
    
    def generate_response(self, user_message: str, context: str, memories: List[Memory]) -> str:
        """生成响应"""
        msg_lower = user_message.lower()
        
        if any(word in msg_lower for word in ['你好', 'hi', 'hello', '嗨']):
            return f"你好！我是{self.agent_name}，很高兴为你服务！\n\n" \
                   "📝 **对话交流** - 我可以和你进行自然语言对话\n" \
                   "🧠 **记忆功能** - 我会记住我们的对话内容\n" \
                   "🔧 **技能执行** - 我可以帮助你完成任务\n\n" \
                   "请告诉我你需要什么帮助？"
        
        if any(word in msg_lower for word in ['你是谁', '介绍', '关于']):
            return f"我是{self.agent_name}，一个智能数字员工。\n\n" \
                   "我可以帮助你：\n" \
                   "• 回答问题和提供信息\n" \
                   "• 执行各种任务\n" \
                   "• 记住重要的信息\n" \
                   "• 学习和改进\n\n" \
                   "有什么我可以帮你的吗？"
        
        if any(word in msg_lower for word in ['搜索', '查找', '找']):
            return f"我正在搜索相关信息...\n\n" \
                   f"根据我的记忆库，我找到 {len(memories)} 条相关信息。\n\n" \
                   "💡 提示：连接LLM API后，我可以提供更准确的搜索结果。"
        
        if any(word in msg_lower for word in ['执行', '运行', '帮我']):
            return f"好的，我收到了你的请求：{user_message}\n\n" \
                   "🔄 正在处理中...\n\n" \
                   "💡 提示：连接LLM API后，我可以执行更复杂的任务。"
        
        responses = [
            f"我理解你的意思：{user_message}",
            f"收到！让我想想关于'{user_message}'...",
            f"这是个有趣的话题！关于'{user_message}'，你怎么看？",
        ]
        
        import random
        base_response = random.choice(responses)
        
        if memories:
            base_response += f"\n\n📚 根据我的记忆：\n"
            for mem in memories[:2]:
                base_response += f"• {mem.content[:100]}...\n"
        
        base_response += f"\n还有什么我可以帮你的吗？"
        
        return base_response
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        conn = sqlite3.connect(str(self.memory_db))
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM memories")
        total_memories = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM memories WHERE category = 'conversation'")
        conversation_memories = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "total_memories": total_memories,
            "conversation_memories": conversation_memories,
            "conversation_history_length": len(self.conversation_history),
            "status": "running"
        }


# FastAPI 应用
app = FastAPI(title=f"{AGENT_NAME} - 智能体运行时")
runtime = SimpleAgentRuntime()

@app.get("/")
async def root():
    return {
        "agent_id": runtime.agent_id,
        "agent_name": runtime.agent_name,
        "status": "running",
        "endpoints": {
            "health": "/health",
            "chat": "/chat",
            "stats": "/stats",
            "websocket": "/ws/chat"
        }
    }

@app.get("/health")
async def health():
    return {"status": "healthy", "agent": runtime.agent_name}

@app.post("/chat")
async def chat(message: Dict[str, Any]):
    """HTTP 对话接口"""
    user_message = message.get("message", "")
    if not user_message:
        return {"error": "Message is required"}
    
    response = runtime.think(user_message)
    
    return {
        "agent_id": runtime.agent_id,
        "agent_name": runtime.agent_name,
        "message": response,
        "timestamp": datetime.now().isoformat()
    }

@app.get("/stats")
async def stats():
    """获取统计信息"""
    return runtime.get_stats()

@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    """WebSocket 对话接口"""
    await websocket.accept()
    print(f"🔗 客户端已连接: {websocket.client}")
    
    try:
        while True:
            # 接收消息
            data = await websocket.receive_text()
            print(f"📨 收到消息: {data}")
            
            message_data = json.loads(data)
            message_type = message_data.get("type", "chat")
            
            if message_type == "chat":
                user_message = message_data.get("message", "")
                response = runtime.think(user_message)
                
                await websocket.send_json({
                    "type": "response",
                    "agent_id": runtime.agent_id,
                    "agent_name": runtime.agent_name,
                    "message": response,
                    "timestamp": datetime.now().isoformat()
                })
                
            elif message_type == "stats":
                await websocket.send_json({
                    "type": "stats",
                    **runtime.get_stats()
                })
                
            elif message_type == "memory":
                query = message_data.get("query", "")
                memories = runtime.search_memories(query, limit=10)
                
                await websocket.send_json({
                    "type": "memory",
                    "memories": [
                        {
                            "id": m.id,
                            "content": m.content,
                            "category": m.category,
                            "importance": m.importance
                        }
                        for m in memories
                    ]
                })
    
    except WebSocketDisconnect:
        print(f"🔌 客户端已断开")
    except Exception as e:
        print(f"❌ WebSocket 错误: {e}")
        await websocket.send_json({
            "type": "error",
            "message": str(e)
        })


def main():
    """主函数"""
    print(f"🚀 {AGENT_NAME} (ID: {AGENT_ID}) 已启动")
    print(f"📂 记忆库: {MEMORY_PATH}")
    print(f"📂 技能库: {SKILLS_PATH}")
    print(f"📂 工作空间: {WORKSPACE_PATH}")
    print(f"\n🌐 HTTP API: http://localhost:8080")
    print(f"🔌 WebSocket: ws://localhost:8080/ws/chat")
    print(f"\n按 Ctrl+C 停止服务\n")
    
    # 启动 Web 服务器
    uvicorn.run(app, host="0.0.0.0", port=8080, log_level="info")


if __name__ == "__main__":
    main()

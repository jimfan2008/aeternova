"""
数字员工记忆系统
基于 SQLite + 向量嵌入的记忆存储
"""

import sqlite3
import json
import uuid
import asyncio
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

@dataclass
class Memory:
    id: str
    agent_id: str
    content: str
    category: str = "general"
    importance: float = 0.5
    embedding: Optional[List[float]] = None
    access_count: int = 0
    last_accessed: Optional[datetime] = None
    created_at: datetime = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.last_accessed is None:
            self.last_accessed = self.created_at
    
    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'agent_id': self.agent_id,
            'content': self.content,
            'category': self.category,
            'importance': self.importance,
            'access_count': self.access_count,
            'last_accessed': self.last_accessed.isoformat() if self.last_accessed else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

class MemoryStore:
    def __init__(self, db_path: str):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
    
    def _init_db(self):
        """初始化数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id TEXT PRIMARY KEY,
                agent_id TEXT NOT NULL,
                content TEXT NOT NULL,
                category TEXT DEFAULT 'general',
                importance REAL DEFAULT 0.5,
                embedding BLOB,
                access_count INTEGER DEFAULT 0,
                last_accessed DATETIME,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_memories_agent 
            ON memories(agent_id)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_memories_category 
            ON memories(category)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_memories_importance 
            ON memories(importance DESC)
        """)
        
        conn.commit()
        conn.close()
    
    def add_memory(
        self,
        agent_id: str,
        content: str,
        category: str = "general",
        importance: float = 0.5,
        embedding: Optional[List[float]] = None
    ) -> Memory:
        """添加新记忆"""
        memory = Memory(
            id=str(uuid.uuid4()),
            agent_id=agent_id,
            content=content,
            category=category,
            importance=importance,
            embedding=embedding
        )
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        embedding_blob = json.dumps(embedding) if embedding else None
        
        cursor.execute("""
            INSERT INTO memories 
            (id, agent_id, content, category, importance, embedding, access_count, last_accessed, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            memory.id,
            memory.agent_id,
            memory.content,
            memory.category,
            memory.importance,
            embedding_blob,
            memory.access_count,
            memory.last_accessed,
            memory.created_at
        ))
        
        conn.commit()
        conn.close()
        
        return memory
    
    def get_memory(self, memory_id: str) -> Optional[Memory]:
        """获取单条记忆"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM memories WHERE id = ?
        """, (memory_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return self._row_to_memory(row)
        return None
    
    def get_memories(
        self,
        agent_id: str,
        category: Optional[str] = None,
        limit: int = 100,
        min_importance: float = 0.0
    ) -> List[Memory]:
        """获取记忆列表"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        query = "SELECT * FROM memories WHERE agent_id = ? AND importance >= ?"
        params = [agent_id, min_importance]
        
        if category:
            query += " AND category = ?"
            params.append(category)
        
        query += " ORDER BY importance DESC, last_accessed DESC LIMIT ?"
        params.append(limit)
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        
        return [self._row_to_memory(row) for row in rows]
    
    def search_memories(
        self,
        agent_id: str,
        query: str,
        limit: int = 10
    ) -> List[Memory]:
        """搜索记忆（简单文本匹配）"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM memories 
            WHERE agent_id = ? AND content LIKE ?
            ORDER BY importance DESC
            LIMIT ?
        """, (agent_id, f'%{query}%', limit))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [self._row_to_memory(row) for row in rows]
    
    def update_memory(self, memory_id: str, **kwargs) -> bool:
        """更新记忆"""
        allowed_fields = ['content', 'category', 'importance', 'embedding']
        updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
        
        if not updates:
            return False
        
        set_clause = ', '.join([f"{k} = ?" for k in updates.keys()])
        values = list(updates.values()) + [memory_id]
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(f"""
            UPDATE memories SET {set_clause} WHERE id = ?
        """, values)
        
        affected = cursor.rowcount
        conn.commit()
        conn.close()
        
        return affected > 0
    
    def increment_access(self, memory_id: str):
        """增加访问计数"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE memories 
            SET access_count = access_count + 1, last_accessed = ?
            WHERE id = ?
        """, (datetime.now(), memory_id))
        
        conn.commit()
        conn.close()
    
    def delete_memory(self, memory_id: str) -> bool:
        """删除记忆"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
        
        affected = cursor.rowcount
        conn.commit()
        conn.close()
        
        return affected > 0
    
    def delete_all_memories(self, agent_id: str) -> int:
        """删除所有记忆"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM memories WHERE agent_id = ?", (agent_id,))
        
        affected = cursor.rowcount
        conn.commit()
        conn.close()
        
        return affected
    
    def get_stats(self, agent_id: str) -> Dict[str, Any]:
        """获取记忆统计"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT COUNT(*), AVG(importance), SUM(access_count)
            FROM memories WHERE agent_id = ?
        """, (agent_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        return {
            'total_memories': row[0] or 0,
            'avg_importance': row[1] or 0.0,
            'total_accesses': row[2] or 0,
        }
    
    def _row_to_memory(self, row: tuple) -> Memory:
        """将数据库行转换为Memory对象"""
        embedding = None
        if row[5]:
            try:
                embedding = json.loads(row[5])
            except:
                pass
        
        return Memory(
            id=row[0],
            agent_id=row[1],
            content=row[2],
            category=row[3],
            importance=row[4],
            embedding=embedding,
            access_count=row[6],
            last_accessed=datetime.fromisoformat(row[7]) if row[7] else None,
            created_at=datetime.fromisoformat(row[8]) if row[8] else None
        )


class MemoryManager:
    """记忆管理器 - 管理多个数字员工的记忆"""
    
    def __init__(self, base_path: str = "/data/agents"):
        self.base_path = Path(base_path)
        self.stores: Dict[str, MemoryStore] = {}
    
    def get_store(self, agent_id: str) -> MemoryStore:
        """获取指定数字员工的记忆库"""
        if agent_id not in self.stores:
            db_path = self.base_path / agent_id / "memory" / "conversations.db"
            self.stores[agent_id] = MemoryStore(str(db_path))
        return self.stores[agent_id]
    
    async def add_memory(
        self,
        agent_id: str,
        content: str,
        category: str = "general",
        importance: float = 0.5,
        embedding: Optional[List[float]] = None
    ) -> Memory:
        """添加记忆"""
        store = self.get_store(agent_id)
        
        # 如果提供了文本但没有embedding，生成embedding
        if not embedding and content:
            embedding = await self._generate_embedding(content)
        
        return store.add_memory(agent_id, content, category, importance, embedding)
    
    async def retrieve_memories(
        self,
        agent_id: str,
        query: str,
        limit: int = 10,
        use_vector: bool = True
    ) -> List[Memory]:
        """检索相关记忆"""
        store = self.get_store(agent_id)
        
        if use_vector:
            # 向量检索
            query_embedding = await self._generate_embedding(query)
            memories = store.get_memories(agent_id, limit=limit * 2)
            
            # 计算相似度并排序
            scored_memories = []
            for memory in memories:
                if memory.embedding:
                    similarity = self._cosine_similarity(query_embedding, memory.embedding)
                    scored_memories.append((similarity, memory))
            
            scored_memories.sort(key=lambda x: x[0], reverse=True)
            return [m for _, m in scored_memories[:limit]]
        else:
            # 文本检索
            return store.search_memories(agent_id, query, limit)
    
    async def _generate_embedding(self, text: str) -> List[float]:
        """生成文本嵌入向量"""
        # 这里应该调用 LLM API 生成嵌入
        # 暂时使用简单的哈希模拟
        import hashlib
        hash_value = int(hashlib.md5(text.encode()).hexdigest(), 16)
        vector = []
        for i in range(128):  # 128维向量
            vector.append(((hash_value >> i) & 1) * 2 - 1)
        return vector
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """计算余弦相似度"""
        if not vec1 or not vec2:
            return 0.0
        
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = sum(a * a for a in vec1) ** 0.5
        norm2 = sum(a * a for a in vec2) ** 0.5
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)


# 全局实例
memory_manager = MemoryManager()

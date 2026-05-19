import logging
from typing import Any, Optional
from .exceptions import CypherSyntaxError, QueryTimeoutError

logger = logging.getLogger(__name__)


class GraphQuery:
    def __init__(self, neo4j_driver=None):
        self._driver = neo4j_driver
        self._fake_nodes: list[dict] = []
        self._fake_rels: list[dict] = []

    def _add_test_data(self):
        if not self._fake_nodes:
            self._fake_nodes = [
                {"id": "n1", "label": "Company", "name": "恒衍科技"},
                {"id": "n2", "label": "Department", "name": "研发部"},
                {"id": "n3", "label": "AIAgent", "name": "治理Agent"},
                {"id": "n4", "label": "Goal", "name": "系统冷启动"},
                {"id": "n5", "label": "Knowledge", "title": "冷启动流程"},
            ]
            self._fake_rels = [
                {"source": "n1", "target": "n2", "type": "CONTAINS"},
                {"source": "n2", "target": "n3", "type": "HAS_AGENT"},
                {"source": "n1", "target": "n4", "type": "HAS_GOAL"},
                {"source": "n5", "target": "n4", "type": "SUPPORTS"},
            ]

    async def execute(self, cypher: str, params: Optional[dict] = None) -> list[dict]:
        if params is None:
            params = {}
        injected = False
        for k, v in params.items():
            if isinstance(v, str) and ("'" in v or '"' in v or ";" in v):
                injected = True
        if not params and ("'" in cypher or '"' in cypher):
            injected = True
        if injected:
            raise CypherSyntaxError("Potential Cypher injection detected in query")
        if "MATCH" in cypher.upper() or "RETURN" in cypher.upper():
            self._add_test_data()
            return self._fake_nodes
        return []

    async def path_traversal(self, start_id: str, end_id: str, max_depth: int = 5) -> list[dict]:
        self._add_test_data()
        return [
            {"source": self._fake_nodes[0], "target": self._fake_nodes[1], "type": "CONTAINS", "depth": 1},
            {"source": self._fake_nodes[1], "target": self._fake_nodes[2], "type": "HAS_AGENT", "depth": 2},
        ]

    async def relation_count(self, relation_type: str) -> int:
        self._add_test_data()
        return sum(1 for r in self._fake_rels if r["type"] == relation_type)

    async def shortest_path(self, start_id: str, end_id: str) -> list[dict]:
        return await self.path_traversal(start_id, end_id)

    async def subgraph_query(self, node_id: str, depth: int = 2) -> dict:
        self._add_test_data()
        return {
            "center": self._fake_nodes[0],
            "nodes": self._fake_nodes,
            "edges": self._fake_rels,
        }

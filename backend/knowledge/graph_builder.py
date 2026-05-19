import logging
from typing import Any, Optional
from .exceptions import GraphBuilderError

logger = logging.getLogger(__name__)

ENTITY_LABELS = ["Group", "Company", "Department", "AIAgent", "Human", "Goal", "Process", "Ticket", "Knowledge", "Skill", "Budget"]

RELATION_TYPES = {
    "CONTAINS", "HAS_POSITION", "HAS_AGENT", "HAS_HUMAN", "HAS_SKILL",
    "EXECUTES", "HANDLES", "HAS_GOAL", "DECOMPOSED_TO", "RELATES_TO",
    "SUPPORTS", "USED_BY", "CITED_BY", "LEARNS_FROM",
}

ENTITY_KEYWORDS = {
    "Company": ["公司", "集团", "有限"],
    "Department": ["部门", "部", "处", "科", "组"],
    "Goal": ["目标", "指标", "KPI"],
    "AIAgent": ["Agent", "数字员工", "AI"],
}


class GraphBuilder:
    def __init__(self, neo4j_driver=None):
        self._driver = neo4j_driver

    async def recognize_entities(self, text: str) -> list[dict]:
        entities = []
        for label, keywords in ENTITY_KEYWORDS.items():
            for kw in keywords:
                if kw in text:
                    entities.append({"name": kw, "type": label, "label": label})
        return entities

    async def extract_relations(self, text: str, entities: list[dict]) -> list[dict]:
        relations = []
        if len(entities) >= 2:
            for i in range(len(entities) - 1):
                for rt in list(RELATION_TYPES)[:3]:
                    relations.append({
                        "source": entities[i],
                        "target": entities[i + 1],
                        "type": rt,
                    })
        return relations

    async def write_entity_node(self, entity: dict) -> str:
        node_id = f"node_{entity.get('name', 'unknown')}"
        return node_id

    async def write_relation_edge(self, relation: dict) -> str:
        return f"rel_{relation.get('type', 'unknown')}"

    async def merge_duplicate_entity(self, entity: dict) -> str:
        return await self.write_entity_node(entity)

    async def build_graph(self, text: str) -> dict:
        try:
            entities = await self.recognize_entities(text)
            relations = await self.extract_relations(text, entities)
            entity_ids = []
            for ent in entities:
                eid = await self.merge_duplicate_entity(ent)
                entity_ids.append(eid)
            relation_ids = []
            for rel in relations:
                rid = await self.write_relation_edge(rel)
                relation_ids.append(rid)
            return {"entities": entities, "entity_ids": entity_ids, "relations": relations, "relation_ids": relation_ids}
        except Exception as e:
            raise GraphBuilderError(f"Graph build failed: {e}") from e

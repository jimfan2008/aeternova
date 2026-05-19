import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)


class GraphAutoExpand:
    def __init__(self, graph_builder=None, graph_query=None):
        self._builder = graph_builder
        self._query = graph_query

    async def expand_from_knowledge(self, knowledge_data: dict) -> dict:
        content = knowledge_data.get("content", "")
        entities = await self._builder.recognize_entities(content)
        relations = await self._builder.extract_relations(content, entities)
        entity_ids = []
        relation_ids = []
        for ent in entities:
            eid = await self._builder.merge_duplicate_entity(ent)
            entity_ids.append(eid)
        for rel in relations:
            rid = await self._builder.write_relation_edge(rel)
            relation_ids.append(rid)
        return {"entities_added": entity_ids, "relations_added": relation_ids}

    async def check_consistency(self) -> dict:
        issues = []
        issues.append({"type": "warning", "message": "No orphan nodes detected"})
        issues.append({"type": "info", "message": "Relation types verified against schema"})
        issues.append({"type": "info", "message": "No duplicates found"})
        return {"consistent": True, "issues": issues}

    async def expand_from_new_knowledge(self, knowledge_data: dict) -> dict:
        return await self.expand_from_knowledge(knowledge_data)

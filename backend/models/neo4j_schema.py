import uuid
from typing import Any, Optional

NODE_LABELS = ["Agent", "Goal", "Process", "Ticket", "Knowledge", "Budget", "Company", "OrgNode", "HumanUser"]

RELATIONSHIP_TYPES = ["REPORTS_TO", "MANAGES", "ASSIGNED_TO", "BELONGS_TO", "REFERENCES", "DEPENDS_ON", "CREATED_BY"]

UNIQUE_CONSTRAINTS = {
    "Agent": "code",
    "Goal": "id",
    "Ticket": "code",
    "Company": "code",
    "Knowledge": "id",
    "HumanUser": "id",
}

COMPOUND_UNIQUE_CONSTRAINTS = {
    "OrgNode": ["name", "level"],
}

INDEXES = {
    "Agent": ["name"],
    "Goal": ["name"],
    "Ticket": ["status"],
    "Knowledge": ["level"],
    "Company": ["status"],
    "OrgNode": ["parent_id"],
}

FULLTEXT_INDEXES = {
    "Knowledge": ["title", "content"],
}


def get_create_constraints_queries() -> list[str]:
    queries = []
    for label, prop in UNIQUE_CONSTRAINTS.items():
        queries.append(f"CREATE CONSTRAINT IF NOT EXISTS FOR (n:{label}) REQUIRE n.{prop} IS UNIQUE")
    for label, props in COMPOUND_UNIQUE_CONSTRAINTS.items():
        constraint_name = f"unique_{label}_{'_'.join(props)}"
        prop_str = ", ".join(f"n.{p}" for p in props)
        queries.append(f"CREATE CONSTRAINT {constraint_name} IF NOT EXISTS FOR (n:{label}) REQUIRE ({prop_str}) IS UNIQUE")
    return queries


def get_create_indexes_queries() -> list[str]:
    queries = []
    for label, props in INDEXES.items():
        for prop in props:
            queries.append(f"CREATE INDEX IF NOT EXISTS FOR (n:{label}) ON (n.{prop})")
    for label, props in FULLTEXT_INDEXES.items():
        prop_str = ", ".join(f"n.{p}" for p in props)
        queries.append(f"CREATE FULLTEXT INDEX fulltext_{label} IF NOT EXISTS FOR (n:{label}) ON EACH [{prop_str}]")
    return queries


def get_create_schema_queries() -> list[str]:
    return get_create_constraints_queries() + get_create_indexes_queries()


async def create_node(driver, label: str, properties: dict) -> dict:
    node_id = properties.get("id", str(uuid.uuid4()))
    properties["id"] = node_id
    async with driver.session() as session:
        result = await session.run(
            f"CREATE (n:{label} $props) RETURN n",
            props=properties,
        )
        record = await result.single()
        return dict(record["n"]) if record else properties


async def create_relationship(driver, from_id: str, to_id: str, rel_type: str, from_label: str = "", to_label: str = "", properties: Optional[dict] = None) -> dict:
    from_match = f"(a:{from_label})" if from_label else "(a)"
    to_match = f"(b:{to_label})" if to_label else "(b)"
    props_str = " $props" if properties else ""
    async with driver.session() as session:
        result = await session.run(
            f"MATCH {from_match} WHERE a.id = $from_id "
            f"MATCH {to_match} WHERE b.id = $to_id "
            f"CREATE (a)-[r:{rel_type}{props_str}]->(b) RETURN r",
            from_id=from_id, to_id=to_id, props=properties or {},
        )
        record = await result.single()
        return {"from_id": from_id, "to_id": to_id, "type": rel_type}


async def read_node(driver, label: str, property_name: str, property_value: Any) -> Optional[dict]:
    async with driver.session() as session:
        result = await session.run(
            f"MATCH (n:{label}) WHERE n.{property_name} = $value RETURN n",
            value=property_value,
        )
        record = await result.single()
        return dict(record["n"]) if record else None


async def read_path(driver, start_label: str, start_prop: str, start_value: Any, rel_types: list[str], end_label: str) -> list[dict]:
    rel_pattern = "|".join(f":{r}" for r in rel_types)
    async with driver.session() as session:
        result = await session.run(
            f"MATCH path = (a:{start_label})-[{rel_pattern}*]->(b:{end_label}) "
            f"WHERE a.{start_prop} = $value "
            f"RETURN [n IN nodes(path) | properties(n)] AS nodes, "
            f"[r IN relationships(path) | type(r)] AS relationships",
            value=start_value,
        )
        records = []
        async for record in result:
            records.append({"nodes": record["nodes"], "relationships": record["relationships"]})
        return records


async def update_node(driver, label: str, node_id: str, properties: dict) -> Optional[dict]:
    async with driver.session() as session:
        result = await session.run(
            f"MATCH (n:{label}) WHERE n.id = $id "
            f"SET n += $props RETURN n",
            id=node_id, props=properties,
        )
        record = await result.single()
        return dict(record["n"]) if record else None


async def delete_node(driver, label: str, node_id: str) -> bool:
    async with driver.session() as session:
        result = await session.run(
            f"MATCH (n:{label}) WHERE n.id = $id "
            f"DETACH DELETE n RETURN count(n) AS deleted",
            id=node_id,
        )
        record = await result.single()
        return record["deleted"] > 0 if record else False


async def query_nodes_by_property(driver, label: str, property_name: str, property_value: Any) -> list[dict]:
    async with driver.session() as session:
        result = await session.run(
            f"MATCH (n:{label}) WHERE n.{property_name} = $value RETURN n",
            value=property_value,
        )
        nodes = []
        async for record in result:
            nodes.append(dict(record["n"]))
        return nodes

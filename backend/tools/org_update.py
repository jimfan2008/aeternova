import logging
from typing import Optional

logger = logging.getLogger(__name__)


class CircularHierarchyError(Exception):
    pass


class OrphanNodeError(Exception):
    pass


class OrgUpdateTool:
    def __init__(self, db_pool=None, neo4j_client=None):
        self._pool = db_pool
        self._neo4j = neo4j_client
        self._local_nodes: dict[str, dict] = {}
        self._local_edges: list[tuple[str, str]] = []

    async def merge_departments(self, source_dept_id: str, target_dept_id: str) -> dict:
        if not await self._node_exists(source_dept_id):
            raise ValueError(f"源部门不存在: {source_dept_id}")
        if not await self._node_exists(target_dept_id):
            raise ValueError(f"目标部门不存在: {target_dept_id}")

        if await self._has_cycle_after_merge(source_dept_id, target_dept_id):
            raise CircularHierarchyError("合并操作会导致循环层级")

        members = await self._get_children(source_dept_id)

        if self._neo4j:
            async with self._neo4j.session() as session:
                await session.run(
                    "MATCH (source:Department {id: $sid}) "
                    "MATCH (target:Department {id: $tid}) "
                    "OPTIONAL MATCH (source)-[r:HAS_AGENT|HAS_HUMAN]->(member) "
                    "MERGE (member)-[:MERGED_TO]->(target) "
                    "DETACH DELETE source",
                    sid=source_dept_id, tid=target_dept_id,
                )

        await self._sync_permissions(source_dept_id, target_dept_id)
        await self._sync_goals(source_dept_id, target_dept_id)
        await self._sync_agent_assignments(source_dept_id, target_dept_id)

        return {
            "operation": "merge",
            "source": source_dept_id,
            "target": target_dept_id,
            "moved_members": members,
            "status": "success",
        }

    async def split_department(self, dept_id: str, new_dept_ids: list[str], allocation: dict[str, list[str]]) -> dict:
        if not await self._node_exists(dept_id):
            raise ValueError(f"部门不存在: {dept_id}")

        for nd_id in new_dept_ids:
            if await self._node_exists(nd_id):
                raise ValueError(f"新部门已存在: {nd_id}")

        for nd_id, member_ids in allocation.items():
            await self._create_node(nd_id, "部门")

        all_allocated = set()
        for members in allocation.values():
            all_allocated.update(members)

        await self._sync_permissions(dept_id, new_dept_ids[0] if new_dept_ids else "")
        await self._sync_goals(dept_id, new_dept_ids[0] if new_dept_ids else "")

        return {
            "operation": "split",
            "source": dept_id,
            "new_departments": new_dept_ids,
            "allocation": allocation,
            "status": "success",
        }

    async def revoke_department(self, dept_id: str, reassign_target: Optional[str] = None) -> dict:
        if not await self._node_exists(dept_id):
            raise ValueError(f"部门不存在: {dept_id}")

        members = await self._get_children(dept_id)

        if reassign_target:
            if not await self._node_exists(reassign_target):
                raise ValueError(f"目标部门不存在: {reassign_target}")
            for member_id in members:
                await self._move_member(member_id, dept_id, reassign_target)

        await self._detect_orphans()

        if self._neo4j:
            async with self._neo4j.session() as session:
                await session.run(
                    "MATCH (d:Department {id: $did}) DETACH DELETE d",
                    did=dept_id,
                )

        return {
            "operation": "revoke",
            "department": dept_id,
            "reassigned_to": reassign_target,
            "affected_members": members,
            "status": "success",
        }

    async def detect_orphans(self) -> list[dict]:
        orphans = []

        all_ids = set(self._local_nodes.keys())
        parent_ids = set()
        for parent, child in self._local_edges:
            parent_ids.add(parent)

        for node_id in all_ids:
            if node_id not in parent_ids:
                node = self._local_nodes.get(node_id, {})
                if node.get("level") != "集团":
                    orphans.append({"id": node_id, "name": node.get("name", ""), "level": node.get("level", "")})

        return orphans

    async def check_circular_hierarchy(self) -> list[list[str]]:
        visited: set[str] = set()
        path: list[str] = []
        cycles: list[list[str]] = []

        def dfs(node_id: str):
            if node_id in path:
                cycle_start = path.index(node_id)
                cycles.append(path[cycle_start:] + [node_id])
                return
            if node_id in visited:
                return
            visited.add(node_id)
            path.append(node_id)
            for parent, child in self._local_edges:
                if parent == node_id:
                    dfs(child)
            path.pop()

        for node_id in list(self._local_nodes.keys()):
            dfs(node_id)

        return cycles

    async def _node_exists(self, node_id: str) -> bool:
        if self._neo4j:
            async with self._neo4j.session() as session:
                result = await session.run("MATCH (n {id: $id}) RETURN count(n) > 0 AS exists", id=node_id)
                record = await result.single()
                return record["exists"] if record else False
        return node_id in self._local_nodes

    async def _has_cycle_after_merge(self, source_id: str, target_id: str) -> bool:
        edges = list(self._local_edges)
        for parent, child in edges:
            if child == source_id:
                edges.append((parent, target_id))
            if child == target_id:
                edges.append((parent, source_id))

        visited: set[str] = set()
        path: set[str] = set()

        def dfs(node: str) -> bool:
            if node in path:
                return True
            if node in visited:
                return False
            visited.add(node)
            path.add(node)
            for p, c in edges:
                if p == node:
                    if dfs(c):
                        return True
            path.remove(node)
            return False

        return dfs(source_id) or dfs(target_id)

    async def _get_children(self, node_id: str) -> list[str]:
        if self._neo4j:
            async with self._neo4j.session() as session:
                result = await session.run(
                    "MATCH (n {id: $id})-[r:HAS_AGENT|HAS_HUMAN]->(child) RETURN child.id AS id",
                    id=node_id,
                )
                return [record["id"] async for record in result]
        return [child for parent, child in self._local_edges if parent == node_id]

    async def _create_node(self, node_id: str, level: str):
        self._local_nodes[node_id] = {"id": node_id, "name": node_id, "level": level, "status": "启用"}

    async def _move_member(self, member_id: str, from_dept: str, to_dept: str):
        if self._neo4j:
            async with self._neo4j.session() as session:
                await session.run(
                    "MATCH (member {id: $mid})-[r:HAS_AGENT|HAS_HUMAN]->(old {id: $oid}) "
                    "DELETE r "
                    "WITH member "
                    "MATCH (new {id: $nid}) "
                    "CREATE (member)-[:MERGED_TO]->(new)",
                    mid=member_id, oid=from_dept, nid=to_dept,
                )

    async def _sync_permissions(self, source_id: str, target_id: str):
        pass

    async def _sync_goals(self, source_id: str, target_id: str):
        pass

    async def _sync_agent_assignments(self, source_id: str, target_id: str):
        pass

    async def _detect_orphans(self):
        orphans = await self.detect_orphans()
        if orphans:
            logger.warning("检测到孤立节点: %s", orphans)

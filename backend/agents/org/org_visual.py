from typing import TypedDict


class OrgChartNode(TypedDict):
    id: str
    name: str
    level: str
    parent: str | None
    children: list[str]
    members: list[dict]
    positions: list[dict]


class OrgChart(TypedDict):
    nodes: list[OrgChartNode]


_chart_nodes: dict[str, OrgChartNode] = {}


def _set_chart_nodes(nodes: dict[str, OrgChartNode]) -> None:
    global _chart_nodes
    _chart_nodes = nodes


async def get_org_chart() -> OrgChart:
    if _chart_nodes:
        return OrgChart(nodes=list(_chart_nodes.values()))
    return OrgChart(nodes=[
        OrgChartNode(id="org-root", name="集团", level="集团", parent=None, children=["org-A", "org-B"], members=[], positions=[]),
        OrgChartNode(id="org-A", name="公司A", level="公司", parent="org-root", children=["org-A-1"], members=[], positions=[]),
        OrgChartNode(id="org-A-1", name="部门A1", level="部门", parent="org-A", children=[], members=[], positions=[]),
        OrgChartNode(id="org-B", name="公司B", level="公司", parent="org-root", children=[], members=[], positions=[]),
    ])


async def get_org_chart_summary() -> dict:
    chart = await get_org_chart()
    levels = {}
    for node in chart["nodes"]:
        level = node["level"]
        if level not in levels:
            levels[level] = 0
        levels[level] += 1
    return {"total_nodes": len(chart["nodes"]), "levels": levels}

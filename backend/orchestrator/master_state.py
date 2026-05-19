from typing import TypedDict, Optional


class Intent(TypedDict, total=False):
    type: str
    description: str
    confidence: float


class Entity(TypedDict, total=False):
    name: str
    type: str
    value: str


class Document(TypedDict, total=False):
    id: str
    content: str
    score: float
    source: str


class Triple(TypedDict, total=False):
    subject: str
    predicate: str
    obj: str


class Action(TypedDict, total=False):
    step: int
    name: str
    subgraph: str
    tool: str
    params: dict
    status: str


class Result(TypedDict, total=False):
    step: int
    action: str
    success: bool
    output: str
    data: dict


class Reflection(TypedDict, total=False):
    success: bool
    lessons: list[str]
    improvements: list[str]
    issues: list[str]


class Knowledge(TypedDict, total=False):
    title: str
    content: str
    tags: list[str]
    source: str


class OrgContext(TypedDict, total=False):
    org_id: str
    org_name: str
    level: str
    parent_id: Optional[str]


class BudgetContext(TypedDict, total=False):
    budget_id: str
    total_amount: float
    used_amount: float
    remaining: float


class MasterState(TypedDict, total=False):
    dialog_id: str
    user_input: str
    dialog_history: list[dict]

    intent: Intent
    entities: list[Entity]
    confidence: float

    rag_results: list[Document]
    kg_results: list[Triple]
    fused_context: str

    execution_plan: list[Action]
    current_action: Action

    action_results: list[Result]
    final_response: str

    reflection: Reflection
    distilled_knowledge: list[Knowledge]

    agent_id: str
    tenant_id: str
    org_context: OrgContext
    budget_context: BudgetContext

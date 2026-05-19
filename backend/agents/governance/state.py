from typing import TypedDict, Optional


class Anomaly(TypedDict):
    anomaly_id: str
    severity: str
    description: str
    source: str


class Approval(TypedDict):
    approval_id: str
    title: str
    status: str


class GovernanceDashboard(TypedDict):
    ai_status: dict
    goal_completion: dict
    cost_usage: dict
    anomaly_count: int
    ticket_stats: dict


class GovernanceState(TypedDict):
    monitoring_scope: str
    dashboard_data: GovernanceDashboard
    anomalies: list[Anomaly]
    pending_approvals: list[Approval]


def create_initial_governance_state(monitoring_scope: str = "集团") -> GovernanceState:
    return GovernanceState(
        monitoring_scope=monitoring_scope,
        dashboard_data=GovernanceDashboard(
            ai_status={},
            goal_completion={},
            cost_usage={},
            anomaly_count=0,
            ticket_stats={},
        ),
        anomalies=[],
        pending_approvals=[],
    )

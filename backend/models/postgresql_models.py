import uuid
from datetime import datetime, date
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Column, String, Integer, Float, Numeric, DateTime, Date,
    Enum, ForeignKey, Text, UniqueConstraint, CheckConstraint,
    Index, JSON, event, func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.ext.hybrid import hybrid_property


class Base(DeclarativeBase):
    pass


class AIAgent(Base):
    __tablename__ = "ai_agents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    level: Mapped[str] = mapped_column(String(10), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    capabilities: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    skills: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="启用")
    tenant_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint("length(name) >= 1 AND length(name) <= 100", name="ck_agent_name_length"),
        CheckConstraint("level IN ('集团', '公司', '部门')", name="ck_agent_level"),
        CheckConstraint("role IN ('执行员', '协调员', '分析师', '管理员', '自定义')", name="ck_agent_role"),
        CheckConstraint("status IN ('启用', '停用', '注销')", name="ck_agent_status"),
        Index("ix_agent_code", "code", unique=True),
        Index("ix_agent_tenant", "tenant_id"),
    )


class Goal(Base):
    __tablename__ = "goals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(2000), nullable=True)
    target_value: Mapped[float] = mapped_column(Float, nullable=False)
    deadline_start: Mapped[date] = mapped_column(Date, nullable=False)
    deadline_end: Mapped[date] = mapped_column(Date, nullable=False)
    responsible_person: Mapped[str] = mapped_column(String(36), nullable=False)
    level: Mapped[str] = mapped_column(String(10), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    progress: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="草稿")
    tenant_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint("length(name) >= 1 AND length(name) <= 200", name="ck_goal_name_length"),
        CheckConstraint("description IS NULL OR length(description) <= 2000", name="ck_goal_desc_length"),
        CheckConstraint("target_value IS NOT NULL", name="ck_goal_target_value"),
        CheckConstraint("deadline_end >= deadline_start", name="ck_goal_deadline"),
        CheckConstraint("level IN ('集团', '公司', '部门', 'AI')", name="ck_goal_level"),
        CheckConstraint("progress >= 0 AND progress <= 100", name="ck_goal_progress"),
        CheckConstraint("status IN ('草稿', '执行中', '已完成', '已关闭')", name="ck_goal_status"),
        Index("ix_goal_tenant", "tenant_id"),
    )


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    source: Mapped[str] = mapped_column(String(10), nullable=False)
    type: Mapped[str] = mapped_column(String(10), nullable=False)
    content: Mapped[str] = mapped_column(String(10000), nullable=False)
    executor: Mapped[str] = mapped_column(String(36), nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="创建")
    result: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    related_goal: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    tenant_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint("source IN ('人类指令', 'AI决策', '系统操作')", name="ck_ticket_source"),
        CheckConstraint("type IN ('任务', '审批', '查询', '通知')", name="ck_ticket_type"),
        CheckConstraint("length(content) >= 1 AND length(content) <= 10000", name="ck_ticket_content"),
        CheckConstraint("status IN ('创建', '执行中', '待验证', '已完成', '归档')", name="ck_ticket_status"),
        Index("ix_ticket_code", "code", unique=True),
        Index("ix_ticket_tenant", "tenant_id"),
    )


class KnowledgeItem(Base):
    __tablename__ = "knowledge_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(String(50000), nullable=False)
    level: Mapped[str] = mapped_column(String(10), nullable=False)
    tags: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    version: Mapped[float] = mapped_column(Float, default=1.0)
    creator: Mapped[str] = mapped_column(String(36), nullable=False)
    source_type: Mapped[str] = mapped_column(String(10), nullable=False)
    visibility: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    tenant_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint("length(title) >= 1 AND length(title) <= 200", name="ck_knowledge_title_length"),
        CheckConstraint("length(content) >= 1 AND length(content) <= 50000", name="ck_knowledge_content_length"),
        CheckConstraint("level IN ('集团', '公司', '部门', '个人')", name="ck_knowledge_level"),
        CheckConstraint("source_type IN ('人工上传', 'AI蒸馏', '外部采集')", name="ck_knowledge_source_type"),
        CheckConstraint("version >= 1.0", name="ck_knowledge_version"),
        Index("ix_knowledge_tenant", "tenant_id"),
    )


class Budget(Base):
    __tablename__ = "budgets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    level: Mapped[str] = mapped_column(String(10), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    used_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0.00)
    alert_threshold: Mapped[float] = mapped_column(Float, nullable=False, default=80.0)
    overrun_policy: Mapped[str] = mapped_column(String(10), nullable=False)
    organization: Mapped[str] = mapped_column(String(200), nullable=False)
    effective_start: Mapped[date] = mapped_column(Date, nullable=False)
    effective_end: Mapped[date] = mapped_column(Date, nullable=False)
    tenant_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint("level IN ('集团', '公司', '部门', 'AI')", name="ck_budget_level"),
        CheckConstraint("total_amount > 0", name="ck_budget_total_amount"),
        CheckConstraint("used_amount >= 0", name="ck_budget_used_amount"),
        CheckConstraint("alert_threshold >= 0 AND alert_threshold <= 100", name="ck_budget_alert_threshold"),
        CheckConstraint("overrun_policy IN ('预警', '阻断')", name="ck_budget_overrun_policy"),
        CheckConstraint("effective_end >= effective_start", name="ck_budget_period"),
        Index("ix_budget_tenant", "tenant_id"),
    )


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="启用")
    data_space_id: Mapped[str] = mapped_column(String(36), nullable=False, default=lambda: f"ds_{str(uuid.uuid4())[:8]}")
    tenant_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint("length(name) >= 1 AND length(name) <= 200", name="ck_company_name_length"),
        CheckConstraint("status IN ('启用', '停用', '注销')", name="ck_company_status"),
        UniqueConstraint("name", "tenant_id", name="uq_company_name_tenant"),
        Index("ix_company_code", "code", unique=True),
        Index("ix_company_tenant", "tenant_id"),
    )


class OrgNode(Base):
    __tablename__ = "org_nodes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    level: Mapped[str] = mapped_column(String(10), nullable=False)
    parent_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("org_nodes.id"), nullable=True)
    positions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    members: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="启用")
    tenant_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())

    parent = relationship("OrgNode", remote_side="OrgNode.id", backref="children")

    __table_args__ = (
        CheckConstraint("length(name) >= 1 AND length(name) <= 200", name="ck_org_name_length"),
        CheckConstraint("level IN ('集团', '公司', '部门')", name="ck_org_level"),
        CheckConstraint("status IN ('启用', '停用')", name="ck_org_status"),
        Index("ix_org_tenant", "tenant_id"),
        Index("ix_org_parent", "parent_id"),
    )


class ApprovalItem(Base):
    __tablename__ = "approval_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(String(10000), nullable=False)
    submitter: Mapped[str] = mapped_column(String(36), nullable=False)
    approval_flow: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="待审批")
    decision_record: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    tenant_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    submitted_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint("length(title) >= 1 AND length(title) <= 200", name="ck_approval_title_length"),
        CheckConstraint("length(content) >= 1 AND length(content) <= 10000", name="ck_approval_content_length"),
        CheckConstraint("status IN ('待审批', '审批中', '已通过', '已拒绝')", name="ck_approval_status"),
        Index("ix_approval_tenant", "tenant_id"),
    )

from alembic import op
import sqlalchemy as sa

revision = "001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ai_agents",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("code", sa.String(20), unique=True, nullable=False),
        sa.Column("level", sa.String(10), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("capabilities", sa.Text, nullable=True),
        sa.Column("skills", sa.Text, nullable=True),
        sa.Column("status", sa.String(10), nullable=False, server_default="启用"),
        sa.Column("tenant_id", sa.String(36), nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
    )

    op.create_table(
        "goals",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("description", sa.String(2000), nullable=True),
        sa.Column("target_value", sa.Float, nullable=False),
        sa.Column("deadline_start", sa.Date, nullable=False),
        sa.Column("deadline_end", sa.Date, nullable=False),
        sa.Column("responsible_person", sa.String(36), nullable=False),
        sa.Column("level", sa.String(10), nullable=False),
        sa.Column("type", sa.String(50), nullable=False),
        sa.Column("progress", sa.Float, server_default="0.0"),
        sa.Column("status", sa.String(10), nullable=False, server_default="草稿"),
        sa.Column("tenant_id", sa.String(36), nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
    )

    op.create_table(
        "tickets",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("code", sa.String(20), unique=True, nullable=False),
        sa.Column("source", sa.String(10), nullable=False),
        sa.Column("type", sa.String(10), nullable=False),
        sa.Column("content", sa.String(10000), nullable=False),
        sa.Column("executor", sa.String(36), nullable=False),
        sa.Column("status", sa.String(10), nullable=False, server_default="创建"),
        sa.Column("result", sa.Text, nullable=True),
        sa.Column("related_goal", sa.String(36), nullable=True),
        sa.Column("tenant_id", sa.String(36), nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
    )

    op.create_table(
        "knowledge_items",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("content", sa.String(50000), nullable=False),
        sa.Column("level", sa.String(10), nullable=False),
        sa.Column("tags", sa.Text, nullable=True),
        sa.Column("version", sa.Float, server_default="1.0"),
        sa.Column("creator", sa.String(36), nullable=False),
        sa.Column("source_type", sa.String(10), nullable=False),
        sa.Column("visibility", sa.String(20), nullable=True),
        sa.Column("tenant_id", sa.String(36), nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
    )

    op.create_table(
        "budgets",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("level", sa.String(10), nullable=False),
        sa.Column("type", sa.String(50), nullable=False),
        sa.Column("total_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("used_amount", sa.Numeric(12, 2), server_default="0.00"),
        sa.Column("alert_threshold", sa.Float, nullable=False, server_default="80.0"),
        sa.Column("overrun_policy", sa.String(10), nullable=False),
        sa.Column("organization", sa.String(200), nullable=False),
        sa.Column("effective_start", sa.Date, nullable=False),
        sa.Column("effective_end", sa.Date, nullable=False),
        sa.Column("tenant_id", sa.String(36), nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
    )

    op.create_table(
        "companies",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("code", sa.String(20), unique=True, nullable=False),
        sa.Column("status", sa.String(10), nullable=False, server_default="启用"),
        sa.Column("data_space_id", sa.String(36), nullable=False),
        sa.Column("tenant_id", sa.String(36), nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
    )

    op.create_table(
        "org_nodes",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("level", sa.String(10), nullable=False),
        sa.Column("parent_id", sa.String(36), sa.ForeignKey("org_nodes.id"), nullable=True),
        sa.Column("positions", sa.Text, nullable=True),
        sa.Column("members", sa.Text, nullable=True),
        sa.Column("status", sa.String(10), nullable=False, server_default="启用"),
        sa.Column("tenant_id", sa.String(36), nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
    )

    op.create_table(
        "approval_items",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("content", sa.String(10000), nullable=False),
        sa.Column("submitter", sa.String(36), nullable=False),
        sa.Column("approval_flow", sa.Text, nullable=False),
        sa.Column("status", sa.String(10), nullable=False, server_default="待审批"),
        sa.Column("decision_record", sa.Text, nullable=True),
        sa.Column("tenant_id", sa.String(36), nullable=True),
        sa.Column("submitted_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("actor_id", sa.String(36), nullable=False),
        sa.Column("actor_type", sa.String(10), nullable=False),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("resource_type", sa.String(50), nullable=False),
        sa.Column("resource_id", sa.String(36), nullable=False),
        sa.Column("before_value", sa.Text, nullable=True),
        sa.Column("after_value", sa.Text, nullable=True),
        sa.Column("changed_fields", sa.Text, nullable=True),
        sa.Column("trigger_source", sa.String(36), nullable=True),
        sa.Column("tenant_id", sa.String(36), nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
    )

    op.create_table(
        "version_snapshots",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("resource_type", sa.String(50), nullable=False),
        sa.Column("resource_id", sa.String(36), nullable=False),
        sa.Column("version", sa.Float, nullable=False),
        sa.Column("snapshot", sa.Text, nullable=False),
        sa.Column("change_reason", sa.String(500), nullable=True),
        sa.Column("actor_id", sa.String(36), nullable=False),
        sa.Column("trigger_source", sa.String(36), nullable=True),
        sa.Column("tenant_id", sa.String(36), nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("version_snapshots")
    op.drop_table("audit_logs")
    op.drop_table("approval_items")
    op.drop_table("org_nodes")
    op.drop_table("companies")
    op.drop_table("budgets")
    op.drop_table("knowledge_items")
    op.drop_table("tickets")
    op.drop_table("goals")
    op.drop_table("ai_agents")

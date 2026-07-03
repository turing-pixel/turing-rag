"""Add is_system flag to knowledge_bases

Revision ID: add_kb_is_system
Revises: add_workflow_tables
Create Date: 2026-06-03

"""

from alembic import op
import sqlalchemy as sa


revision = "add_kb_is_system"
down_revision = "add_workflow_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "knowledge_bases",
        sa.Column("is_system", sa.Boolean(), nullable=False, server_default="false"),
    )
    op.alter_column("knowledge_bases", "is_system", server_default=None)


def downgrade() -> None:
    op.drop_column("knowledge_bases", "is_system")

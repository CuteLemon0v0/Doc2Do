"""Add Markdown generation previews and workflow confirmation.

Revision ID: 20261228_0002
Revises: 20261218_0001
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261228_0002"
down_revision: str | None = "20261218_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "workflows", sa.Column("revision", sa.Integer(), server_default="1", nullable=False)
    )
    op.add_column("workflows", sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True))
    op.create_table(
        "generation_previews",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("block_ids", sa.JSON(), nullable=False),
        sa.Column("request_digest", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
            name=op.f("fk_generation_previews_workspace_id_workspaces"),
        ),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["documents.id"],
            ondelete="CASCADE",
            name=op.f("fk_generation_previews_document_id_documents"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_generation_previews")),
    )
    op.create_index("ix_generation_previews_expires_at", "generation_previews", ["expires_at"])


def downgrade() -> None:
    op.drop_table("generation_previews")
    op.drop_column("workflows", "confirmed_at")
    op.drop_column("workflows", "revision")


"""add section metadata to document chunks

Revision ID: 6fe4b4c35160
Revises: 609f7b80e18a
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "6fe4b4c35160"
down_revision: Union[str, Sequence[str], None] = "609f7b80e18a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add section metadata columns safely
    op.add_column(
        "document_chunks",
        sa.Column("section_title", sa.String(length=255), nullable=True),
    )

    op.add_column(
        "document_chunks",
        sa.Column("section_number", sa.String(length=50), nullable=True),
    )

    op.add_column(
        "document_chunks",
        sa.Column("parent_title", sa.String(length=255), nullable=True),
    )

    op.add_column(
        "document_chunks",
        sa.Column("parent_number", sa.String(length=50), nullable=True),
    )

    op.add_column(
        "document_chunks",
        sa.Column(
            "level",
            sa.Integer(),
            nullable=False,
            server_default="1",
        ),
    )

    # 2. Backfill existing records
    op.execute(
        """
        UPDATE document_chunks
        SET section_title = 'Legacy / Unknown Section'
        WHERE section_title IS NULL
        """
    )

    # 3. Make section_title required
    op.alter_column(
        "document_chunks",
        "section_title",
        existing_type=sa.String(length=255),
        nullable=False,
    )

    # 4. Add constraints and index
    op.create_check_constraint(
        "ck_document_chunk_level_positive",
        "document_chunks",
        "level >= 1",
    )

    op.create_index(
        "ix_document_chunks_document_section",
        "document_chunks",
        ["document_id", "section_number"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_document_chunks_document_section",
        table_name="document_chunks",
    )

    op.drop_constraint(
        "ck_document_chunk_level_positive",
        "document_chunks",
        type_="check",
    )

    op.drop_column("document_chunks", "level")
    op.drop_column("document_chunks", "parent_number")
    op.drop_column("document_chunks", "parent_title")
    op.drop_column("document_chunks", "section_number")
    op.drop_column("document_chunks", "section_title")


"""add BM25 index to document chunks

Revision ID: 4089386942c7
Revises: 67c552f3dadf
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "4089386942c7"
down_revision: Union[str, Sequence[str], None] = "67c552f3dadf"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Enable ParadeDB BM25 and create the document chunks index."""

    # Ensure the ParadeDB search extension is available.
    op.execute(
        "CREATE EXTENSION IF NOT EXISTS pg_search"
    )

    # Create the BM25 index.
    # IF NOT EXISTS handles the index already created manually
    # in the migration test database.
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS document_chunks_bm25_idx
        ON document_chunks
        USING paradedb (
            id,
            tenant_id,
            document_id,
            content,
            section_title,
            parent_title
        )
        """
    )


def downgrade() -> None:
    """Remove the BM25 index."""

    op.execute(
        "DROP INDEX IF EXISTS document_chunks_bm25_idx"
    )

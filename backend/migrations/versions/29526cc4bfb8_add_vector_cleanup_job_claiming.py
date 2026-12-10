
"""add vector cleanup job claiming

Revision ID: 29526cc4bfb8
Revises: 7d0c729c0694
Create Date: 2026-12-10 01:45:23.117080

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '29526cc4bfb8'
down_revision: Union[str, Sequence[str], None] = '7d0c729c0694'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add claimed_at column.
    op.add_column(
        'vector_cleanup_jobs',
        sa.Column(
            'claimed_at',
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )

    # Add index for claimed_at.
    op.create_index(
        'ix_vector_cleanup_jobs_claimed_at',
        'vector_cleanup_jobs',
        ['claimed_at'],
        unique=False,
    )

    # Update status constraint to allow processing.
    op.drop_constraint(
        'ck_vector_cleanup_job_status_valid',
        'vector_cleanup_jobs',
        type_='check',
    )

    op.create_check_constraint(
        'ck_vector_cleanup_job_status_valid',
        'vector_cleanup_jobs',
        "status IN ('pending', 'processing', 'completed', 'failed')",
    )


def downgrade() -> None:
    # Restore the original status constraint.
    op.drop_constraint(
        'ck_vector_cleanup_job_status_valid',
        'vector_cleanup_jobs',
        type_='check',
    )

    op.create_check_constraint(
        'ck_vector_cleanup_job_status_valid',
        'vector_cleanup_jobs',
        "status IN ('pending', 'completed', 'failed')",
    )

    # Remove claimed_at index and column.
    op.drop_index(
        'ix_vector_cleanup_jobs_claimed_at',
        table_name='vector_cleanup_jobs',
    )

    op.drop_column(
        'vector_cleanup_jobs',
        'claimed_at',
    )

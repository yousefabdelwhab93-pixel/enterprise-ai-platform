
import uuid
from datetime import datetime

from sqlalchemy import (
    String,
    Integer,
    DateTime,
    ForeignKey,
    Text,
    CheckConstraint,
    UniqueConstraint,
    Index,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.core.database import Base


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    __table_args__ = (
        CheckConstraint(
            "chunk_index >= 0",
            name="ck_document_chunk_index_non_negative",
        ),
        CheckConstraint(
            "char_count >= 0",
            name="ck_document_chunk_char_count_non_negative",
        ),
        CheckConstraint(
            "level >= 1",
            name="ck_document_chunk_level_positive",
        ),
        UniqueConstraint(
            "document_id",
            "chunk_index",
            name="uq_document_chunk_index",
        ),
        Index(
            "ix_document_chunks_tenant_document",
            "tenant_id",
            "document_id",
        ),
        Index(
            "ix_document_chunks_document_section",
            "document_id",
            "section_number",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    chunk_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    char_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    section_title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    section_number: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    parent_title: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    parent_number: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    level: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

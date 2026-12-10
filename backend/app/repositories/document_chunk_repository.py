
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import select, delete
from sqlalchemy.orm import Session

from backend.app.models.document_chunk import DocumentChunk

if TYPE_CHECKING:
    from backend.app.services.document_processing.semantic_chunker import (
        SemanticChunk,
    )


class DocumentChunkRepository:

    def __init__(self, db: Session):
        self.db = db

    def create_many(
        self,
        document_id: uuid.UUID,
        tenant_id: uuid.UUID,
        chunks: list["SemanticChunk"],
    ) -> list[DocumentChunk]:

        if not chunks:
            return []

        chunk_records = []

        for global_index, chunk in enumerate(chunks):
            chunk_records.append(
                DocumentChunk(
                    document_id=document_id,
                    tenant_id=tenant_id,

                    # One sequential index across the entire document.
                    chunk_index=global_index,

                    content=chunk.content,
                    char_count=len(chunk.content),

                    # Section metadata.
                    section_title=chunk.section_title,
                    section_number=chunk.section_number,
                    parent_title=chunk.parent_title,
                    parent_number=chunk.parent_number,
                    level=chunk.level,
                )
            )

        self.db.add_all(chunk_records)
        self.db.flush()

        return chunk_records

    def get_by_document(
        self,
        document_id: uuid.UUID,
        tenant_id: uuid.UUID,
    ) -> list[DocumentChunk]:

        statement = (
            select(DocumentChunk)
            .where(
                DocumentChunk.document_id == document_id,
                DocumentChunk.tenant_id == tenant_id,
            )
            .order_by(DocumentChunk.chunk_index)
        )

        return list(self.db.scalars(statement).all())

    def get_by_ids(
        self,
        chunk_ids: list[uuid.UUID],
        tenant_id: uuid.UUID,
    ) -> list[DocumentChunk]:
        """
        Retrieve specific chunks while enforcing tenant isolation.

        Note:
        SQL does not guarantee that returned records follow
        the order of chunk_ids. The retrieval service should
        restore the original Milvus ranking.
        """

        if not chunk_ids:
            return []

        statement = (
            select(DocumentChunk)
            .where(
                DocumentChunk.id.in_(chunk_ids),
                DocumentChunk.tenant_id == tenant_id,
            )
        )

        return list(self.db.scalars(statement).all())

    def delete_by_document(
        self,
        document_id: uuid.UUID,
        tenant_id: uuid.UUID,
    ) -> int:

        statement = (
            delete(DocumentChunk)
            .where(
                DocumentChunk.document_id == document_id,
                DocumentChunk.tenant_id == tenant_id,
            )
        )

        result = self.db.execute(statement)

        return result.rowcount or 0


import uuid

from backend.app.core.database import SessionLocal
from backend.app.repositories.document_chunk_repository import (
    DocumentChunkRepository,
)
from backend.app.services.document_processing.semantic_chunker import (
    SemanticChunk,
)


def test_document_chunk_repository():

    db = SessionLocal()

    try:
        repository = DocumentChunkRepository(db)

        # Existing document and tenant used for testing.
        document_id = uuid.UUID(
            "aa1a7a5c-775e-44f5-a5f9-5494c8714697"
        )

        tenant_id = uuid.UUID(
            "77a3143a-2b56-4f88-ab53-be7d467e3333"
        )

        # Remove previous test data inside this transaction.
        # The final rollback restores the original database state.
        repository.delete_by_document(
            document_id=document_id,
            tenant_id=tenant_id,
        )

        # Create SemanticChunk objects with section metadata.
        chunks = [
            SemanticChunk(
                content="This is the first test chunk.",
                chunk_index=0,
                section_title="Authentication",
                section_number="3.5",
                parent_title="Work Completed",
                parent_number="3",
                level=2,
                char_count=len("This is the first test chunk."),
            ),
            SemanticChunk(
                content="This is the second test chunk.",
                chunk_index=1,
                section_title="Authentication",
                section_number="3.5",
                parent_title="Work Completed",
                parent_number="3",
                level=2,
                char_count=len("This is the second test chunk."),
            ),
            SemanticChunk(
                content="This is the third test chunk.",
                chunk_index=0,
                section_title="Executive Summary",
                section_number="1",
                parent_title=None,
                parent_number=None,
                level=1,
                char_count=len("This is the third test chunk."),
            ),
        ]

        # 1. Create chunks.
        created_chunks = repository.create_many(
            document_id=document_id,
            tenant_id=tenant_id,
            chunks=chunks,
        )

        assert len(created_chunks) == 3

        print("Create Many: Passed")

        # 2. Verify global sequential indexing.
        assert [
            chunk.chunk_index for chunk in created_chunks
        ] == [0, 1, 2]

        print("Global Chunk Index: Passed")

        # 3. Retrieve chunks.
        retrieved_chunks = repository.get_by_document(
            document_id=document_id,
            tenant_id=tenant_id,
        )

        assert len(retrieved_chunks) == 3

        assert [
            chunk.chunk_index for chunk in retrieved_chunks
        ] == [0, 1, 2]

        assert [
            chunk.content for chunk in retrieved_chunks
        ] == [
            chunk.content for chunk in chunks
        ]

        print("Get By Document: Passed")

        # 4. Verify section metadata.
        first_chunk = retrieved_chunks[0]
        third_chunk = retrieved_chunks[2]

        assert first_chunk.section_title == "Authentication"
        assert first_chunk.section_number == "3.5"
        assert first_chunk.parent_title == "Work Completed"
        assert first_chunk.parent_number == "3"
        assert first_chunk.level == 2

        assert third_chunk.section_title == "Executive Summary"
        assert third_chunk.section_number == "1"
        assert third_chunk.parent_title is None
        assert third_chunk.parent_number is None
        assert third_chunk.level == 1

        print("Section Metadata: Passed")
        print("Top-Level Metadata: Passed")

        # 5. Verify character counts.
        assert all(
            chunk.char_count == len(chunk.content)
            for chunk in retrieved_chunks
        )

        print("Character Count: Passed")

        # 6. Delete chunks.
        deleted_count = repository.delete_by_document(
            document_id=document_id,
            tenant_id=tenant_id,
        )

        assert deleted_count == 3

        print("Delete By Document: Passed")

        # 7. Verify deletion.
        remaining_chunks = repository.get_by_document(
            document_id=document_id,
            tenant_id=tenant_id,
        )

        assert len(remaining_chunks) == 0

        print("Delete Verification: Passed")

        print("\nAll Document Chunk Repository Tests Passed")

    finally:
        # Restore the database to its original state.
        db.rollback()
        db.close()


if __name__ == "__main__":
    test_document_chunk_repository()

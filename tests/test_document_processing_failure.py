
import uuid
from unittest.mock import patch

from sqlalchemy.orm import Session

from backend.app.core.database import engine
from backend.app.repositories.document_repository import (
    DocumentRepository,
)
from backend.app.repositories.document_chunk_repository import (
    DocumentChunkRepository,
)
from backend.app.services.document_processing.processor import (
    DocumentProcessingService,
)
from backend.app.services.document_processing.semantic_chunker import (
    SemanticChunk,
)


DOCUMENT_ID = uuid.UUID(
    "aa1a7a5c-775e-44f5-a5f9-5494c8714697"
)

TENANT_ID = uuid.UUID(
    "77a3143a-2b56-4f88-ab53-be7d467e3333"
)


def chunk_snapshot(chunks):
    """Create comparable snapshots of existing chunks."""
    return [
        (
            chunk.chunk_index,
            chunk.content,
            chunk.char_count,
            chunk.section_title,
            chunk.section_number,
            chunk.parent_title,
            chunk.parent_number,
            chunk.level,
        )
        for chunk in chunks
    ]


def test_document_processing_failure():

    connection = engine.connect()
    transaction = connection.begin()

    db = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
    )

    try:
        # 1. Retrieve document.
        document = DocumentRepository.get_by_id(
            db=db,
            document_id=DOCUMENT_ID,
            tenant_id=TENANT_ID,
        )

        assert document is not None
        assert document.is_active is True

        repository = DocumentChunkRepository(db)

        # 2. Get existing chunks.
        old_chunks = repository.get_by_document(
            document_id=DOCUMENT_ID,
            tenant_id=TENANT_ID,
        )

        # If no previous chunks exist, create a sentinel chunk.
        if not old_chunks:
            sentinel = SemanticChunk(
                content="Previous successful processing data.",
                chunk_index=0,
                section_title="Previous Processing",
                section_number="1",
                parent_title=None,
                parent_number=None,
                level=1,
                char_count=len(
                    "Previous successful processing data."
                ),
            )

            repository.create_many(
                document_id=DOCUMENT_ID,
                tenant_id=TENANT_ID,
                chunks=[sentinel],
            )

            db.commit()

            old_chunks = repository.get_by_document(
                document_id=DOCUMENT_ID,
                tenant_id=TENANT_ID,
            )

        old_snapshot = chunk_snapshot(old_chunks)

        assert len(old_snapshot) > 0

        print("Existing Chunks Prepared: Passed")

        # 3. Prepare fake document content.
        fake_file_content = b"Mock document content"

        fake_extracted_text = """
        1. Introduction

        Machine learning allows systems to learn from data.
        It is used in many real-world applications.

        2. Deep Learning

        Deep learning uses neural networks with multiple layers.
        CNNs are commonly used for image processing.
        """

        # 4. Mock external dependencies.
        with (
            patch(
                "backend.app.services.document_processing.processor.storage_client.download_file",
                return_value=fake_file_content,
            ) as mock_download,

            patch(
                "backend.app.services.document_processing.processor.DocumentExtractor.extract_text",
                return_value=fake_extracted_text,
            ),

            patch(
                "backend.app.services.document_processing.processor.JinaEmbeddingClient"
            ) as mock_jina,
        ):

            # 5. Simulate Jina API failure.
            fake_jina_instance = mock_jina.return_value

            fake_jina_instance.embed_texts_for_similarity.side_effect = (
                RuntimeError("Simulated Jina API failure")
            )

            # 6. Run processing and expect failure.
            try:
                DocumentProcessingService.process_document(
                    db=db,
                    document_id=DOCUMENT_ID,
                    tenant_id=TENANT_ID,
                )

                raise AssertionError(
                    "Expected processing to fail."
                )

            except RuntimeError as exc:
                assert "Simulated Jina API failure" in str(exc)

                print("Jina Failure Simulation: Passed")

            # 7. Verify storage was accessed.
            mock_download.assert_called_once()

            print("Storage Download: Passed")

            # 8. Verify old chunks still exist.
            remaining_chunks = repository.get_by_document(
                document_id=DOCUMENT_ID,
                tenant_id=TENANT_ID,
            )

            new_snapshot = chunk_snapshot(remaining_chunks)

            assert new_snapshot == old_snapshot

            print("Old Chunks Preserved: Passed")

            # 9. Verify document status.
            failed_document = DocumentRepository.get_by_id(
                db=db,
                document_id=DOCUMENT_ID,
                tenant_id=TENANT_ID,
            )

            assert failed_document is not None
            assert failed_document.status == "failed"

            print("Document Failure Status: Passed")

            print(
                f"\nPreserved Chunks: {len(remaining_chunks)}"
            )

            print(
                "\nAll Failure & Recovery Tests Passed"
            )

    finally:
        db.close()

        if transaction.is_active:
            transaction.rollback()

        connection.close()


if __name__ == "__main__":
    test_document_processing_failure()

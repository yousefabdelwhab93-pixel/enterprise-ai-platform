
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


DOCUMENT_ID = uuid.UUID(
    "aa1a7a5c-775e-44f5-a5f9-5494c8714697"
)

TENANT_ID = uuid.UUID(
    "77a3143a-2b56-4f88-ab53-be7d467e3333"
)


def test_document_processing_service():

    # 1. Create an external database transaction.
    connection = engine.connect()
    transaction = connection.begin()

    # Session commits will use SAVEPOINTs.
    db = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
    )

    try:

        # 2. Retrieve the existing document.
        document = DocumentRepository.get_by_id(
            db=db,
            document_id=DOCUMENT_ID,
            tenant_id=TENANT_ID,
        )

        assert document is not None
        assert document.is_active is True

        # 3. Prepare mock file content.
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
            ) as mock_extract,

            patch(
                "backend.app.services.document_processing.processor.JinaEmbeddingClient"
            ) as mock_jina,

            patch(
                "backend.app.services.document_processing.processor.MilvusDBClient"
            ) as mock_milvus,
        ):

            # 5. Configure dynamic fake embeddings.
            fake_jina_instance = mock_jina.return_value

            # Embeddings used by Semantic Chunking.
            fake_jina_instance.embed_texts_for_similarity.side_effect = (
                lambda texts: [
                    [1.0, 0.0, 0.0]
                    for _ in texts
                ]
            )

            # Passage embeddings used by Milvus.
            fake_jina_instance.embed_documents.side_effect = (
                lambda texts: [
                    [0.1] * 1024
                    for _ in texts
                ]
            )

            # Configure Milvus mock.
            fake_milvus_instance = mock_milvus.return_value

            fake_milvus_instance.has_collection.return_value = True

            fake_milvus_instance.insert_chunks.return_value = {
                "insert_count": 1
            }

            # 6. Run the complete processing pipeline.
            processed_document = (
                DocumentProcessingService.process_document(
                    db=db,
                    document_id=DOCUMENT_ID,
                    tenant_id=TENANT_ID,
                )
            )

            # 7. Verify document status.
            assert processed_document is not None
            assert processed_document.status == "processed"

            assert (
                processed_document.extracted_text
                == fake_extracted_text
            )

            print("Document Processing Status: Passed")

            # 8. Verify storage download.
            mock_download.assert_called_once()

            print("Storage Download: Passed")

            # 9. Verify text extraction.
            mock_extract.assert_called_once()

            print("Text Extraction: Passed")

            # 10. Verify chunk creation.
            repository = DocumentChunkRepository(db)

            chunks = repository.get_by_document(
                document_id=DOCUMENT_ID,
                tenant_id=TENANT_ID,
            )

            assert len(chunks) > 0

            print("Chunk Creation: Passed")

            # 11. Verify global chunk indexing.
            assert [
                chunk.chunk_index for chunk in chunks
            ] == list(range(len(chunks)))

            print("Global Chunk Index: Passed")

            # 12. Verify chunk content and character count.
            assert all(
                chunk.content.strip()
                for chunk in chunks
            )

            assert all(
                chunk.char_count == len(chunk.content)
                for chunk in chunks
            )

            print("Chunk Content: Passed")
            print("Character Count: Passed")

            # 13. Verify section metadata.
            assert all(
                chunk.section_title
                for chunk in chunks
            )

            assert all(
                chunk.level >= 1
                for chunk in chunks
            )

            print("Section Metadata: Passed")

            # 14. Verify Jina was mocked.
            mock_jina.assert_called_once()

            print("Jina Mock: Passed")

            # 15. Verify passage embeddings.
            fake_jina_instance.embed_documents.assert_called_once()

            embedded_texts = (
                fake_jina_instance.embed_documents.call_args.args[0]
            )

            assert len(embedded_texts) == len(chunks)

            print("Jina Passage Embeddings: Passed")

            # 16. Verify Milvus insertion.
            fake_milvus_instance.insert_chunks.assert_called_once()

            inserted_records = (
                fake_milvus_instance.insert_chunks.call_args.kwargs[
                    "chunks"
                ]
            )

            assert len(inserted_records) == len(chunks)

            assert all(
                len(record["embedding"]) == 1024
                for record in inserted_records
            )

            assert all(
                record["tenant_id"] == str(TENANT_ID)
                for record in inserted_records
            )

            assert all(
                record["document_id"] == str(DOCUMENT_ID)
                for record in inserted_records
            )

            assert [
                record["chunk_id"] for record in inserted_records
            ] == [
                str(chunk.id) for chunk in chunks
            ]

            print("Milvus Vector Insertion: Passed")

            print(
                f"\nTotal Generated Chunks: {len(chunks)}"
            )

            print(
                "\nAll Document Processing Tests Passed"
            )

    finally:

        # 17. Close the session.
        db.close()

        # 18. Roll back the external transaction.
        # This also reverses commits made by the service.
        if transaction.is_active:
            transaction.rollback()

        connection.close()


if __name__ == "__main__":
    test_document_processing_service()

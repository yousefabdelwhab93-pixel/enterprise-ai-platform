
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
from backend.app.repositories.vector_cleanup_job_repository import (
    VectorCleanupJobRepository,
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


def chunk_snapshot(chunks):
    """Create comparable snapshots of existing chunks."""

    return [
        (
            chunk.id,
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


def run_vector_failure_test(failure_stage):

    connection = engine.connect()
    transaction = connection.begin()

    db = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
    )

    try:

        # 1. Retrieve existing document.
        document = DocumentRepository.get_by_id(
            db=db,
            document_id=DOCUMENT_ID,
            tenant_id=TENANT_ID,
        )

        assert document is not None
        assert document.is_active is True

        # 2. Snapshot existing chunks.
        repository = DocumentChunkRepository(db)

        old_chunks = repository.get_by_document(
            document_id=DOCUMENT_ID,
            tenant_id=TENANT_ID,
        )

        assert len(old_chunks) > 0

        old_snapshot = chunk_snapshot(old_chunks)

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

            patch(
                "backend.app.services.document_processing.processor.MilvusDBClient"
            ) as mock_milvus,
        ):

            fake_jina_instance = mock_jina.return_value

            # Semantic chunking embeddings.
            fake_jina_instance.embed_texts_for_similarity.side_effect = (
                lambda texts: [
                    [1.0, 0.0, 0.0]
                    for _ in texts
                ]
            )

            fake_milvus_instance = mock_milvus.return_value
            fake_milvus_instance.has_collection.return_value = True

            # 5. Configure the selected failure scenario.

            if failure_stage == "jina":

                fake_jina_instance.embed_documents.side_effect = (
                    RuntimeError(
                        "Simulated Jina passage embedding failure"
                    )
                )

                expected_error = (
                    "Simulated Jina passage embedding failure"
                )

            elif failure_stage == "milvus":

                fake_jina_instance.embed_documents.side_effect = (
                    lambda texts: [
                        [0.1] * 1024
                        for _ in texts
                    ]
                )

                fake_milvus_instance.insert_chunks.side_effect = (
                    RuntimeError(
                        "Simulated Milvus insertion failure"
                    )
                )

                expected_error = (
                    "Simulated Milvus insertion failure"
                )

            elif failure_stage == "cleanup_job":

                fake_jina_instance.embed_documents.side_effect = (
                    lambda texts: [
                        [0.1] * 1024
                        for _ in texts
                    ]
                )

                fake_milvus_instance.insert_chunks.return_value = {
                    "insert_count": 2
                }

            else:
                raise ValueError(
                    f"Unknown failure stage: {failure_stage}"
                )

            # 6. Run processing.
            if failure_stage == "cleanup_job":

                result = DocumentProcessingService.process_document(
                    db=db,
                    document_id=DOCUMENT_ID,
                    tenant_id=TENANT_ID,
                )

                assert result is not None
                assert result.status == "processed"

                print(
                    "Document Processing Successful: Passed"
                )

            else:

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

                    assert expected_error in str(exc)

                    print(
                        f"{failure_stage.upper()} Failure Simulation: Passed"
                    )

            # 7. Verify storage access.
            mock_download.assert_called_once()

            print("Storage Download: Passed")

            # 8. Verify PostgreSQL chunks.
            remaining_chunks = repository.get_by_document(
                document_id=DOCUMENT_ID,
                tenant_id=TENANT_ID,
            )

            new_snapshot = chunk_snapshot(remaining_chunks)

            if failure_stage == "cleanup_job":

                # New chunks should replace the old chunks.
                assert new_snapshot != old_snapshot
                assert len(remaining_chunks) == 2

                print("New Chunks Persisted: Passed")

            else:

                # Old chunks must remain unchanged.
                assert new_snapshot == old_snapshot

                print("Old Chunks Preserved: Passed")

            # 9. Verify document status.
            checked_document = DocumentRepository.get_by_id(
                db=db,
                document_id=DOCUMENT_ID,
                tenant_id=TENANT_ID,
            )

            assert checked_document is not None

            expected_status = (
                "processed"
                if failure_stage == "cleanup_job"
                else "failed"
            )

            assert checked_document.status == expected_status

            print(
                f"Document Status ({expected_status}): Passed"
            )

            # 10. Verify failure and compensation behavior.

            if failure_stage == "jina":

                # Milvus must not be initialized because
                # passage embedding failed before insertion.
                mock_milvus.assert_not_called()

                print("Milvus Not Initialized: Passed")

            elif failure_stage == "milvus":

                # Insertion was attempted.
                fake_milvus_instance.insert_chunks.assert_called_once()

                # Compensation must attempt to delete new vectors.
                fake_milvus_instance.delete_chunks_by_ids.assert_called_once()

                inserted_records = (
                    fake_milvus_instance.insert_chunks.call_args.kwargs[
                        "chunks"
                    ]
                )

                inserted_ids = [
                    record["chunk_id"]
                    for record in inserted_records
                ]

                deleted_ids = (
                    fake_milvus_instance
                    .delete_chunks_by_ids
                    .call_args.kwargs["chunk_ids"]
                )

                assert deleted_ids == inserted_ids

                print("Milvus Compensation Attempt: Passed")

            elif failure_stage == "cleanup_job":

                # Verify that new vectors were inserted.
                fake_milvus_instance.insert_chunks.assert_called_once()

                # Old vectors must NOT be deleted by the processor.
                fake_milvus_instance.delete_chunks_by_ids.assert_not_called()

                # Verify the durable cleanup job.
                cleanup_repository = VectorCleanupJobRepository(db)

                pending_jobs = cleanup_repository.get_pending_jobs(
                    limit=100
                )

                old_vector_ids = [
                    str(chunk[0]) for chunk in old_snapshot
                ]

                matching_jobs = [
                    job for job in pending_jobs
                    if job.chunk_ids == old_vector_ids
                ]

                assert len(matching_jobs) == 1

                cleanup_job = matching_jobs[0]

                assert cleanup_job.status == "pending"
                assert cleanup_job.attempts == 0
                assert cleanup_job.last_error is None

                assert cleanup_job.chunk_ids == old_vector_ids

                print("Cleanup Job Created: Passed")
                print("Old Vector IDs Preserved: Passed")
                print("Cleanup Job Status Pending: Passed")
                print("Initial Attempts Equal Zero: Passed")
                print("No Cleanup Error Recorded: Passed")
                print("No Immediate Vector Deletion: Passed")

            print(
                f"\nCurrent Chunks: {len(remaining_chunks)}"
            )

    finally:

        db.close()

        if transaction.is_active:
            transaction.rollback()

        connection.close()


def test_jina_passage_embedding_failure():

    print("\n--- Jina Passage Embedding Failure Test ---")

    run_vector_failure_test("jina")

    print("Jina Passage Embedding Failure Test: Passed")


def test_milvus_insertion_failure():

    print("\n--- Milvus Insertion Failure Test ---")

    run_vector_failure_test("milvus")

    print("Milvus Insertion Failure Test: Passed")


def test_cleanup_job_creation():

    print("\n--- Cleanup Job Creation Test ---")

    run_vector_failure_test("cleanup_job")

    print("Cleanup Job Creation Test: Passed")


if __name__ == "__main__":

    test_jina_passage_embedding_failure()

    test_milvus_insertion_failure()

    test_cleanup_job_creation()

    print("\nAll Vector Failure Tests Passed")

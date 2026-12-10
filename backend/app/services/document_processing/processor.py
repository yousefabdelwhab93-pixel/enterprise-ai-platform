
import logging
from uuid import UUID

from sqlalchemy.orm import Session

from backend.app.core.config import settings

from backend.app.repositories.document_repository import (
    DocumentRepository,
)
from backend.app.repositories.document_chunk_repository import (
    DocumentChunkRepository,
)
from backend.app.repositories.vector_cleanup_job_repository import (
    VectorCleanupJobRepository,
)

from backend.app.integrations.storage.s3 import storage_client
from backend.app.integrations.embeddings.jina import JinaEmbeddingClient
from backend.app.integrations.vector_db.milvus import MilvusDBClient

from backend.app.services.document_processing.extractor import (
    DocumentExtractor,
)
from backend.app.services.document_processing.cleaner import TextCleaner
from backend.app.services.document_processing.structure_splitter import (
    StructureAwareSplitter,
)
from backend.app.services.document_processing.semantic_chunker import (
    SemanticChunker,
)


logger = logging.getLogger(__name__)

EMBEDDING_DIMENSION = 1024


class DocumentProcessingService:

    @staticmethod
    def process_document(
        db: Session,
        document_id: UUID,
        tenant_id: UUID,
    ):

        document = DocumentRepository.get_by_id(
            db=db,
            document_id=document_id,
            tenant_id=tenant_id,
        )

        if document is None:
            return None

        if not document.is_active:
            raise ValueError(
                "Cannot process an inactive document."
            )

        document.status = "processing"
        db.commit()

        milvus_client = None
        new_vector_ids = []
        milvus_insert_attempted = False
        db_committed = False

        try:

            # 1. Download original file.
            file_content = storage_client.download_file(
                object_key=document.storage_path,
            )

            # 2. Extract text.
            extracted_text = DocumentExtractor.extract_text(
                file_content=file_content,
                file_type=document.file_type,
                filename=document.filename,
            )

            if not extracted_text or not extracted_text.strip():
                raise ValueError(
                    "No text could be extracted from the document."
                )

            # 3. Clean text.
            cleaned_text = TextCleaner.clean_text(extracted_text)

            if not cleaned_text:
                raise ValueError(
                    "No text remains after cleaning the document."
                )

            # 4. Split into structured sections.
            sections = StructureAwareSplitter.split_into_sections(
                cleaned_text
            )

            if not sections:
                raise ValueError(
                    "No document sections could be generated."
                )

            # 5. Initialize Jina.
            jina_client = JinaEmbeddingClient(
                api_key=settings.JINA_API_KEY,
                model=(
                    settings.JINA_EMBEDDING_MODEL
                    or "jina-embeddings-v3"
                ),
            )

            # 6. Semantic chunking.
            semantic_chunker = SemanticChunker(
                embedding_client=jina_client,
                similarity_threshold=0.30,
                min_chunk_size=300,
                max_chunk_size=1200,
                merge_similarity_threshold=0.20,
            )

            all_chunks = []

            for section in sections:
                section_chunks = semantic_chunker.chunk_section(
                    section
                )
                all_chunks.extend(section_chunks)

            if not all_chunks:
                raise ValueError(
                    "No chunks could be generated from the document."
                )

            # 7. Prepare PostgreSQL repository.
            chunk_repository = DocumentChunkRepository(db)

            # Keep old chunks and IDs for safe replacement.
            old_chunks = chunk_repository.get_by_document(
                document_id=document_id,
                tenant_id=tenant_id,
            )

            old_vector_ids = [
                str(chunk.id) for chunk in old_chunks
            ]

            # 8. Replace old PostgreSQL chunks inside
            # the current uncommitted transaction.
            chunk_repository.delete_by_document(
                document_id=document_id,
                tenant_id=tenant_id,
            )

            new_chunks = chunk_repository.create_many(
                document_id=document_id,
                tenant_id=tenant_id,
                chunks=all_chunks,
            )

            if not new_chunks:
                raise ValueError(
                    "No database chunk records were created."
                )

            # 9. Generate passage embeddings.
            embeddings = jina_client.embed_documents(
                [chunk.content for chunk in new_chunks]
            )

            if len(embeddings) != len(new_chunks):
                raise ValueError(
                    "Embedding count does not match chunk count."
                )

            for embedding in embeddings:
                if len(embedding) != EMBEDDING_DIMENSION:
                    raise ValueError(
                        "Invalid embedding dimension: "
                        f"expected {EMBEDDING_DIMENSION}, "
                        f"received {len(embedding)}."
                    )

            # 10. Prepare Milvus records.
            milvus_records = []

            for chunk, embedding in zip(new_chunks, embeddings):

                milvus_records.append({
                    "chunk_id": str(chunk.id),
                    "tenant_id": str(tenant_id),
                    "document_id": str(document_id),
                    "chunk_index": chunk.chunk_index,
                    "section_number": chunk.section_number,
                    "embedding": embedding,
                })

            new_vector_ids = [
                record["chunk_id"]
                for record in milvus_records
            ]

            # 11. Initialize Milvus.
            collection_name = settings.MILVUS_COLLECTION_NAME

            milvus_client = MilvusDBClient()

            if not milvus_client.has_collection(collection_name):
                milvus_client.create_vector_collection(
                    collection_name=collection_name,
                    index_type="HNSW",
                    embedding_dimension=EMBEDDING_DIMENSION,
                    metric_type="COSINE",
                )

            # 12. Insert new vectors.
            milvus_insert_attempted = True

            milvus_client.insert_chunks(
                collection_name=collection_name,
                chunks=milvus_records,
                embedding_dimension=EMBEDDING_DIMENSION,
            )

            # 13. Update document metadata.
            document.extracted_text = extracted_text
            document.status = "processed"

            # 14. Create a durable cleanup job
            # in the same PostgreSQL transaction.
            cleanup_job = None

            if old_vector_ids:
                cleanup_repository = VectorCleanupJobRepository(db)

                cleanup_job = cleanup_repository.create_job(
                    collection_name=collection_name,
                    chunk_ids=old_vector_ids,
                )

            # 15. Commit new chunks and cleanup job together.
            db.commit()
            db_committed = True

            db.refresh(document)

            # 16. Leave old vector cleanup to the worker.
            # The worker will claim the job, renew its lease,
            # delete old vectors, and update its status.
            if cleanup_job is not None:
                logger.info(
                    "Vector cleanup job %s created for document %s. "
                    "Waiting for VectorCleanupWorker.",
                    cleanup_job.id,
                    document_id,
                )

            return document

        except Exception:

            # Roll back PostgreSQL changes if commit did not succeed.
            if not db_committed:
                db.rollback()

                # Compensate for a possible partial Milvus insertion.
                if (
                    milvus_client is not None
                    and milvus_insert_attempted
                    and new_vector_ids
                ):
                    try:
                        milvus_client.delete_chunks_by_ids(
                            collection_name=settings.MILVUS_COLLECTION_NAME,
                            chunk_ids=new_vector_ids,
                        )

                    except Exception:
                        logger.exception(
                            "Failed to compensate new Milvus vectors "
                            "for document %s.",
                            document_id,
                        )

                # Mark document as failed in a separate transaction.
                try:
                    failed_document = DocumentRepository.get_by_id(
                        db=db,
                        document_id=document_id,
                        tenant_id=tenant_id,
                    )

                    if failed_document is not None:
                        failed_document.status = "failed"
                        db.commit()

                except Exception:
                    db.rollback()

                    logger.exception(
                        "Failed to update document status to failed."
                    )

            raise

        finally:
            if milvus_client is not None:
                try:
                    milvus_client.close()

                except Exception:
                    logger.exception(
                        "Failed to close Milvus client."
                    )

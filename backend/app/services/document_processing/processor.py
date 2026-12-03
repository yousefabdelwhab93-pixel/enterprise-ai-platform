
from uuid import UUID

from sqlalchemy.orm import Session

from backend.app.core.config import settings

from backend.app.repositories.document_repository import (
    DocumentRepository,
)
from backend.app.repositories.document_chunk_repository import (
    DocumentChunkRepository,
)

from backend.app.integrations.storage.s3 import storage_client
from backend.app.integrations.embeddings.jina import JinaEmbeddingClient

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


class DocumentProcessingService:

    @staticmethod
    def process_document(
        db: Session,
        document_id: UUID,
        tenant_id: UUID,
    ):

        # 1. Retrieve document within the tenant.
        document = DocumentRepository.get_by_id(
            db=db,
            document_id=document_id,
            tenant_id=tenant_id,
        )

        if document is None:
            return None

        # 2. Validate document.
        if not document.is_active:
            raise ValueError(
                "Cannot process an inactive document."
            )

        # 3. Mark document as processing.
        document.status = "processing"
        db.commit()

        try:

            # 4. Download original file from Silo.
            file_content = storage_client.download_file(
                object_key=document.storage_path,
            )

            # 5. Extract text from the document.
            extracted_text = DocumentExtractor.extract_text(
                file_content=file_content,
                file_type=document.file_type,
                filename=document.filename,
            )

            if not extracted_text or not extracted_text.strip():
                raise ValueError(
                    "No text could be extracted from the document."
                )

            # 6. Clean extracted text.
            cleaned_text = TextCleaner.clean_text(
                extracted_text
            )

            if not cleaned_text:
                raise ValueError(
                    "No text remains after cleaning the document."
                )

            # 7. Split the document into structured sections.
            sections = StructureAwareSplitter.split_into_sections(
                cleaned_text
            )

            if not sections:
                raise ValueError(
                    "No document sections could be generated."
                )

            # 8. Initialize Jina Embedding Client.
            jina_client = JinaEmbeddingClient(
                api_key=settings.JINA_API_KEY,
                model=(
                    settings.JINA_EMBEDDING_MODEL
                    or "jina-embeddings-v3"
                ),
            )

            # 9. Initialize Semantic Chunker.
            semantic_chunker = SemanticChunker(
                embedding_client=jina_client,
                similarity_threshold=0.30,
                min_chunk_size=300,
                max_chunk_size=1200,
                merge_similarity_threshold=0.20,
            )

            # 10. Generate semantic chunks for each section.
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

            # 11. Prepare chunk repository.
            chunk_repository = DocumentChunkRepository(db)

            # 12. Delete previous chunks if reprocessing.
            chunk_repository.delete_by_document(
                document_id=document_id,
                tenant_id=tenant_id,
            )

            # 13. Save chunks with their section metadata.
            # Repository assigns a global sequential chunk_index.
            chunk_repository.create_many(
                document_id=document_id,
                tenant_id=tenant_id,
                chunks=all_chunks,
            )

            # 14. Save extracted text.
            document.extracted_text = extracted_text

            # 15. Mark document as processed.
            document.status = "processed"

            # 16. Commit chunks, extracted text, and status together.
            db.commit()
            db.refresh(document)

            return document

        except Exception:

            # Roll back database changes made during processing.
            db.rollback()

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

            raise
